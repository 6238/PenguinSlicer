# The printer connector as one executable: design

Written Tue 2026-12-22, with the owner's decisions of that day. Nothing here is built. It takes up
the entry "Moving the connector to Rust or Go" under
[Known future work](../plans/penguin-slicer-plan.md#known-future-work).

**Terms.** The **Python connector** is the printer connector of today: the file `connector.py`,
run with `uv`. The **Rust connector** is the same program written in Rust. The **executable** is
the one file a user downloads that holds the Rust connector. The **settings folder** is
`printer-connector`, the folder either connector keeps next to its own file. A **connector version**
is the executables for Mac, Windows and Linux built from one state of the Rust connector's folder,
named by its **code id**. The **connector bucket** is `penguinslicer-connector`, a bucket at
Cloudflare R2. The **kill points** are the places round the note of a start where a test ends the
connector. **Trial users** are the few people who use the executable before it is signed.

**Marks.** *Seen* means observed, with the evidence named. *Believed* means taken from
documentation or general knowledge and not tried.

The Rust connector is a straight port with the same interface to the relay, and either connector
works during the transition.

## What a user does

1. Open the documentation page for the executable and copy its one line, for Mac or for Windows.
2. On the computer that will run the printer connector, paste the line into Terminal (Mac) or
   PowerShell (Windows) and press Enter. The line makes a folder, downloads the executable into it
   and starts it.
3. The window shows a pairing code. In PenguinSlicer, open **Add a printer connector** and type it.

There is no `uv`, no Python and no command to learn. Later starts are a double-click on the file,
or its name typed in the window. Closing the window still stops it.

Mac:

```
mkdir -p ~/penguinslicer && cd ~/penguinslicer && curl -fLo download https://penguinslicer.popcornpenguins.com/connector/mac && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
```

Windows:

```
& { $ErrorActionPreference='Stop'; mkdir -Force ~\penguinslicer | Out-Null; cd ~\penguinslicer; Invoke-WebRequest -UseBasicParsing -Uri https://penguinslicer.popcornpenguins.com/connector/windows.exe -OutFile download.exe; Move-Item -Force download.exe penguinslicer-connector.exe; .\penguinslicer-connector.exe }
```

Each line downloads to another name first and stops at the first error, so a download cut short, or
one made while the old program still runs, never replaces or starts anything. Without
`-UseBasicParsing`, Windows may ask a security question
([Microsoft](https://support.microsoft.com/help/5074596)).

A smaller link, "Download the file instead", gives the same executable through the browser.

During the trial only the documentation page has these lines, and trial users are sent its address.
**Add a printer connector** goes on giving the steps for `connector.py`. After the trial it gives
the lines itself, for the computer the page is open on first.

**Pairing already works this way.** *Seen in the code:* `run` with no settings makes its own, shows
a code, offers it every six seconds and makes a new one after fifteen minutes. Only two things
change. Starting with no command means `run`; today it prints the help and stops. And a window
opened by a double-click stays open when the program ends with an error, so that the message can be
read.

**One file for each system.** The Mac file holds both kinds of Mac program, Apple silicon and
Intel, so nobody has to know which Mac they have. The Windows file is for 64-bit Intel and AMD
computers; Windows on Arm runs it by translation (*believed*). A Linux file for 64-bit Intel and AMD
computers is built too, since today's documentation offers Linux. The contained tests build their
own.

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

The answer is on its way: the camera work's current pull request adds a report to the Python
connector that names the TLS version, the cipher and the certificate's form of each connection to a
printer. The status port's arrives when a connector with a real printer is next restarted, and the
file port's at its next use of that port. If it shows an older cipher, the printer's
connections use OpenSSL, the library Python uses today, built into the executable. That makes the
build slower and the file larger, and changes nothing else.

### 3. Mac and Windows, where no contained test can run

The container is Linux. The rest is checked where the files are built, on GitHub's Mac and Windows
machines: the Rust tests, one print against the simulated printer, one update of itself, and the
lock taken by one connector and refused to the other, both ways. All of it passes before a connector
version can be deployed.

What that cannot show is a real home or school network. The connector reads the system's own
`ping`, `arp`, `netsh` and `route` to explain why a printer does not answer, and every one of those
readings is still *believed* today. The port copies them as they are.

No Mac or Windows file has been built yet. One attempt at a Linux file that needs nothing from the
system it runs on failed to compile, and was not followed up. The
[first part of the build](#the-order-of-the-work) settles both.

### 4. The parts with little risk

- **Finding a printer.** Listening for the printers' announcements (UDP port 2021) and the search of
  the network need only ordinary sockets. The form of the announcement stays *believed*, as today.
- **The relay.** The same requests, bodies, waits and abilities, as
  [the contract](../../contracts/connector-relay.md) says. One improvement: the Rust connector
  trusts the certificates the computer trusts, where the Python one uses its own list, so it should
  also work on a network that inspects traffic (*believed*).
- **Sentry.** Nothing to port. The connector sends reports to the relay, and the front server
  decides what goes to Sentry. But the front server keeps only names it finds in the Python source,
  so the Rust build also writes a list of its own names, which is deployed with the connector
  version. Without
  it, Rust errors would arrive with no place in the code.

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

**While both connectors are supported, no key is added to `config.toml` and the start note keeps its
present form.** The Python connector drops keys it does not know when it rewrites the settings, and
takes a start note of another form as damaged, which holds the printer for a while. Going back
depends on this rule.

**The lock is the same one.** The Rust connector locks `run.lock` with the calls the Python one uses:
`flock` on Mac and Linux, and a lock on the file's first byte on Windows. Another kind of lock would let both run on
one settings folder unseen.

The commands stay `run`, `pair` and `status`, with the hidden intervals the tests use.

Some behaviour is easy to miss because it lives mostly in the code:

- An upload is judged by the size the printer lists, not by the printer's reply. The H2S answers
  "426" after a whole file, and that counts as success.
- The data connection is closed with a TLS goodbye first. Without it the end of a file can be lost.
- A first Ctrl-C stops the connector cleanly, and later ones are ignored.
- `run` never points a token at another PenguinSlicer. The address in the settings is used whenever
  there is one. The built-in address, or one given by `--backend`, is used only when there are no
  settings, and `run` refuses to start when `--backend` differs from the settings.
- Settings in the form of before several printers are read and rewritten.
- The connector's group and pairing are read from inside its token.
- On a Mac, when a printer has "no route", the system's own `nc` is asked, to tell a missing
  Local Network permission from a printer that is off.
- The printer library waits longer after each failed connection and asks again for a report after a
  silence. The port has no such library, so these become the connector's own rules.

**Two abilities arrive before the port starts,** and the Rust connector carries both:
`camera_picture`, from the camera's design (on the branch `feature/printer-camera` until it merges),
and the answers to printer warnings, from the work on warnings. The temporary debug mode that the
Python connector gets for the camera's calibration run is not ported.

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

**A computer may refuse the program outright.** In each case the user stays on the Python
connector:

- Windows 11 with **Smart App Control** on blocks unknown unsigned programs, however they were
  downloaded ([Microsoft](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview)).
  It offers no exception for one program (*believed*).
- A managed school computer may allow only approved programs, or run Windows in S mode. A managed Mac
  may have Open Anyway turned off. Terminal or PowerShell may be blocked as well. Only whoever
  manages the computer can change that, and some would refuse a signed program too (*believed*).

So the trial should start on computers their users control.

## Updating at each start

`run` brings itself up to date each time it starts, as the Python connector does, so "restart it"
stays the answer whenever PenguinSlicer needs a newer connector. `pair` and `status` do not update.

1. It reads the address from the settings. When there are none, or they cannot be read, it uses
   the one given by `--backend`, else the built-in address.
2. It takes the lock that allows one run in a settings folder. When another run holds it, it says
   the usual sentence and stops, and changes nothing.
3. It asks PenguinSlicer which connector version it offers, and checks the owner's signature of it
   ([Signing an update](#signing-an-update)). When that is its own, or one built no later, it goes on.
4. Otherwise it downloads the new executable beside its own, under a new random name, and checks its
   size and SHA-256 against the signed statement. When they do not match, because a deploy came in
   between, it asks once more.
5. It starts the new file for a moment to see that the computer allows it to run and that it reports
   the code id and the build time that were signed.
6. It renames its own file aside, under another random name, and the new file into its place. It
   never writes over a program.
7. It lets the lock go and starts the new program, telling it that it comes from an update. The new
   program takes the lock and does not update again in that start.

**One start makes at most one update.** So a mistake in the packing, or two front servers answering
in turn during a deploy, costs one needless download and never a loop.

**The time it may take.** The question and the download each give up after ten seconds without an
answer or a byte, and are tried once more, as the Python connector's are. Together they are given up
after two minutes however steadily bytes arrive, and a download ends at the first byte past the size named.

**When a step fails,** it runs the connector version it has and says so in one line, as today. A
computer that is offline, or whose folder cannot be written to, therefore keeps a working connector.
When the second rename of step 6 fails, it renames its own file back and runs that. A power cut
between the two renames leaves the folder with no `penguinslicer-connector`; the way back is to
paste the line again. Files left over from an update are removed at the next start, once the lock is
held. On Windows the old program cannot be deleted while it runs (*believed*), which is why each gets
a name of its own.

**The window** stays with the connector. On Mac and Linux the new program takes the old one's place.
On Windows the old one waits for the new one, ignores Ctrl-C meanwhile, and ends as the new one ends.

An update fetched this way carries no internet mark, so the warnings of the first download do not
return (*believed*). Smart App Control can still block an unsigned update; the connector then stays on its
old connector version.

**A faulty connector version** is mended by a new one: its change is undone in a new commit, and the
connector version built of that is signed like any other. A printer connector never goes back to one
built earlier. The one fault this cannot mend is in the update itself, or in reading the
settings and taking the lock, which come before it. So those three are kept small, and the build
tries them on each system. If it ever breaks, users paste the line again.

How a school's virus scanner reacts to a program that replaces itself is not known.

### Signing an update

The owner signs each new connector version with [minisign](https://jedisct1.github.io/minisign/), with a
key that is only on the owner's own computer, protected by a password. The public key is built into the
printer connector.

```mermaid
flowchart TB
    A["GitHub builds main<br/>and attests the statement"] --> B["Release<br/>the new one waits"]
    B --> C["Owner's script<br/>checks the attestation, signs"]
    C --> D["Front server<br/>checks the signature, offers it"]
    D --> E["Printer connectors<br/>check the signature, update"]
```

- **The statement** that is signed is the build's report: the code id, the build time, the commit, and the
  size and SHA-256 of every file. A printer connector believes nothing else about an update.
- **A release never waits for a signature.** It goes out with the signed connector version offered
  already, and its last line names the one that waits. People who download the program meanwhile get the
  signed one.
- **The owner's script** has GitHub confirm that its own build of `main` made the statement, and at which
  commit; refuses a build time still to come; shows the address of all changes up to that commit, to the
  program and to the workflow; signs, and sends the signature. So neither the front server nor the connector
  bucket can have it sign anything else. It is one file, kept on the owner's computer, and never updates
  itself.
- **The signature needs no sign-in,** since the front server checks it with the same public keys. It keeps it in
  the state bucket, offers the connector version from then on without another release, and does so after a restart.
  One signed while a deploy replaces it is offered by the new front server too. The next deploy stores the signature beside the files in the connector bucket.
- **Several public keys** may be built in, and any one suffices, so a key can be replaced. A build for
  release fails while there is none.

The exact rules are in [the contract](../../contracts/connector-relay.md#a-connector-version), the
owner's commands in [the deploy commands' README](../../deploy/README.md#signing-a-connector-version).

## Building and publishing

```mermaid
flowchart TB
    A["Change merged to main"] --> B["GitHub builds and tests<br/>one connector version"]
    B --> C["GitHub's build results<br/>kept 90 days"]
    C -->|"deploy command"| D[("Connector bucket<br/>at R2")]
    D -->|"deploy command"| E["Front server's image"]
    E --> F["User's download<br/>or update"]
```

1. **The build.** A merged change to the Rust connector starts GitHub Actions, which builds the
   executables, runs their tests on each system, adds Apple's ad-hoc signature, and keeps the
   results. It makes no release or tag. A pull request runs the same build as a test. GitHub's
   machines are
   [free for public repositories](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
2. **The code id** is made from the Rust connector's folder at a commit, which holds everything a
   connector version is built from: the source, the list of exact libraries, the compiler's version
   and the build script. So it can be worked out from any commit without building, and a change that
   only adds signing gives a new connector version too.
3. **The deploy command** works out the code id of the commit it deploys and looks in the connector
   bucket. If the connector version is not there, it takes it from GitHub's results, checks it and
   stores it. A connector version once stored is never replaced.
4. **The front server gets the files in its image.** The deploy command puts them among the files it
   sends to Railway. The running front server never reads the connector bucket, so a trouble at R2
   or GitHub cannot stop a download. It serves them with no sign-in, as it serves `connector.py`.

### What the build may do

The build runs code written by others: libraries and GitHub's own actions. So the workflow file
says, and a test holds it to these:

- it may read the repository and nothing else (`permissions: contents: read`), and holds no
  credential of PenguinSlicer's. One job alone may also have GitHub attest the build's report; it runs only for
  `main`, never for a pull request, and runs no code of the repository's or of a library's;
- it starts only on a push to `main`, on a pull request, and on a request
  (`push`, `pull_request`, `workflow_dispatch`), never on `pull_request_target` or `workflow_run`;
- every action it uses is named by its full commit;
- the libraries are the ones in the lock file, and a build that would change it fails;
- a run builds the commit it runs at and no other, so GitHub's attestation, which names that commit, covers
  the program's code and the workflow that built it;
- it only checks out that commit and calls the scripts in the Rust connector's folder. The tests that need
  Python packages run in a job of their own, which makes no file that is released.

### Which build is accepted

Anyone may open a pull request, and its results can carry any name. So the deploy command never
looks for results by name across the repository. It finds the commit on `main` that last changed the
Rust connector's folder, following merges only (`--first-parent`), asks for this workflow's runs at
that commit, or at a later one of `main` with the same folder, and accepts a run only when all of these hold:

- it is a run of this workflow's file, started by `push` or `workflow_dispatch`;
- its code came from this repository, not from a fork, and from the branch `main`;
- it succeeded, and its commit is on `main`;
- the build's report names the commit the run was at, and the code id worked out from it here;
- each file has the SHA-256 the report gives, and carries that code id.

It takes the results from that run alone, and checks the digest GitHub gives for them. A fork's
branch may be called `main` as well; the test of this rule includes one.

### When the connector version cannot be had

**A deploy is never stopped by the connector.** When the connector version of its commit is newer than the one
offered now, the deploy command looks for it once, without waiting, and gives it to the front server to
wait for its signature. When it cannot be had, the front
server ships with the one offered now alone. The deploy says so plainly, and ends with a
status of its own that is neither success nor failure. Connectors of an earlier version work with a
newer relay, by the contract's abilities.

An agent deploying a change to the connector gives an option that demands the new connector version.
Only then does the deploy command wait, at most 30 minutes, or ask for a build.

| What it finds | Without the option | With the option |
|---|---|---|
| The connector version is in the connector bucket, or built and accepted | Ships it to wait for a signature | Ships it to wait for a signature |
| GitHub is still building it | Ships the one offered now | Waits, then ships it to wait for a signature |
| The build failed | Ships the one offered now and names the failed build | Stops before touching either service |
| GitHub's results are gone, 90 days after the build | Ships the one offered now | Asks for the build again and waits |
| GitHub or R2 does not answer, or its token is missing | Ships the one offered now | Stops before touching either service |
| The commit is not on `main` (a deploy of unmerged work) and changed the connector | Ships the one offered now | Stops before touching either service |

The files of the connector version offered now come from the connector bucket. When that cannot be
read, they come from PenguinSlicer's own download addresses. Either way they are checked against the signed
statement. When those fail too, or PenguinSlicer does not say what it offers, the newest signed connector
version of the connector bucket is shipped. One lost answer therefore never takes the downloads away.
Before the first signature there is no signed one, and the one served until then goes on being offered,
taken from the download addresses and checked against the SHA-256 given there.

**Only whole connector versions are signed.** When GitHub had no Mac free, the release goes on without the
new connector version, and the same release command run later brings it out.

**A change to the connector alone is deployed too.** The front server counts as changed when the
connector version that waits for a signature is another than before.

**Building a connector version again.** GitHub starts a build only from a branch, and runs a finished one
again only within 30 days. So the deploy command asks for a build of `main`'s newest commit, which holds
the same connector unless a later change to it was merged. Then none is asked for: the later one is the one to
release. The files may differ byte for byte from the first ones, and have
the same code id.

**Putting an earlier release back** leaves the signed connector version offered, since no printer
connector would take an earlier one. A commit from before the Rust connector has none. The download addresses then
answer "not found", and a Rust connector goes on with the connector version it has.

**Clearing up.** After a successful deploy, the deploy command deletes all but the newest 50
connector versions and those just deployed. A rule by age alone would be wrong, since one that has
not changed for a year may still be in use. A connector version is estimated at 10 to 15 MB, so 50
stay under 1 GB, within the 10 GB that [R2 gives free](https://developers.cloudflare.com/r2/pricing/).
A failure to clear up is reported and stops nothing.

### Credentials

**No new credential is needed.** From the settings and [the hosting guide](../guides/hosting.md);
nothing was made or changed at Cloudflare:

- The agents' Cloudflare token may edit every R2 bucket of the account. The setup command already
  makes buckets with it, and keys for reading and writing files are already derived from it. The
  deploy command has no code of its own for a bucket's files. It runs the front server's bucket code,
  in the environment a deploy already needs, and gives it those keys.
- The agents' GitHub token may start builds and read their results.
- The front server's own R2 credential covers only its two buckets. It stays as it is, because the
  files travel in the image.

A deploy today needs Railway's token alone. It will use the Cloudflare and GitHub tokens too; both
are already where deploys are run, and a deploy without them ships the connector version offered now.

**Room for signing.** The build script has an empty step before it keeps the results. Signing fills
it. The addresses, file names, settings folder, pairing and update stay as they are.

**One file for every PenguinSlicer.** A signed file cannot have an address written into it at
download, as `connector.py` has. The executable knows the hosted address. A PenguinSlicer on one
machine serves the files from a folder it is given, and its line ends with `--backend <its address>`,
which the connector saves at its first start and uses from then on.

### New names

| Name | What it is |
|---|---|
| Connector version | The files built from one state of the Rust connector's folder. Never just "version", which already names the front server's release |
| Code id | Twelve hexadecimal digits: the start of git's own hash of the folder `delivery/connector-rust/` at a commit. It decides nothing at the relay, as today |
| `penguinslicer-connector` | The connector bucket, named in the deploy settings |
| `versions/<code id>-<build time>/` | One connector version in it: `mac`, `mac.zip`, `windows.exe`, `linux`, `names.json` (the names for Sentry) and `version.json` (the build's report), which is written last. Without it, the rest counts as absent. `version.json.minisig`, the signature, comes later |
| `/connector/current` | What is offered now: the code id, the build time, each file's size and SHA-256, and the signed statement with its signature |
| `/connector/waiting` | The statement of the connector version that waits for a signature, and the address its signature is sent to |
| `/connector/mac`, `/connector/mac.zip`, `/connector/windows.exe`, `/connector/linux`, `/connector/names.json` | The files. The zip is for the browser |

## Moving from the Python connector, by hand

**No one has to pair again.** The Rust connector reads the same settings folder. Placed in the
folder that holds `connector.py`, it finds the pairing, the token and the printers. The lock in the
settings folder stops both from running at once. `connector.py` never fetches the Rust connector.

These steps go on the documentation page. A print already going on the printer goes on printing.

1. In the window where the printer connector runs, press Ctrl-C. It says "The printer connector is
   stopping." The window is still in the right folder. If there is no window, open a new one and go
   to the folder that holds `connector.py`, as
   [Keep the printer connector running](../user/pages/run-the-printer-connector.md) says.
2. In that window, paste the line for the computer and press Enter.

   Mac:

   ```
   curl -fLo download https://penguinslicer.popcornpenguins.com/connector/mac && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
   ```

   Windows:

   ```
   & { $ErrorActionPreference='Stop'; Invoke-WebRequest -UseBasicParsing -Uri https://penguinslicer.popcornpenguins.com/connector/windows.exe -OutFile download.exe; Move-Item -Force download.exe penguinslicer-connector.exe; .\penguinslicer-connector.exe }
   ```

3. The window says the printer connector is running and names the printers. If it shows a pairing
   code instead, it is in the wrong folder: press Ctrl-C and start again from step 1.
4. In PenguinSlicer, the printer shows its state again within a minute.
5. If the computer starts the printer connector by itself, change that task or login item to start
   `penguinslicer-connector`. Otherwise the Python connector comes back at the next sign-in.

**Going back.** Press Ctrl-C, then start the Python connector as before: `./connector.py run` on a
Mac, `uv run connector.py run` on Windows. It has the same pairing and printers. So leave
`connector.py` and `uv` in place until the Python connector is retired.

**Who is still on the Python connector.** Every connector already reports what it runs on: the
Python one says `CPython` and its version, the Rust one will say `Rust`. Two places show it:

- **In PenguinSlicer,** a printer connector's screen under **Printers** says when it is the Python
  one and links to these steps. Everyone in the Onshape group sees it. It appears after the trial.
- **For the owner,** a new report of the log lists every connector heard in the last 90 days, in all
  Onshape groups, with Python or Rust, its system and when it was last heard. An agent runs
  it on request.

The Python connector can be retired when that list has no Python connector left, or only those the
owner decides to leave behind. A connector not heard for 90 days is not on the list. Until then
`connector.py` is served, kept up to date and tested.

## How the tests prove the port

The relay's behaviour is the same for the two connectors, so most of the proof is the tests that
exist.

| Tests today | For the Rust connector |
|---|---|
| The connector's own fast tests: 1,184 | Rewritten in Rust, with the same fake clock. About 50 are about Python packaging and give way to tests of the update. The recorded tool outputs and the contract's examples are read by both |
| The two halves together on a fake clock: about 200, among them the start rules, the orderings and the link faults | Kept in Python and run against either connector |
| The joined suite's six tests with a printer connector | Kept. They already start it as a separate process, so the command is all that changes. The one for `connector.py` gains a twin for the executable: download, pair, update |
| The Python connector as released, against the new relay | Kept while the Python connector is supported |

One test is new: a settings folder used by the Python connector, then the Rust one, then the Python
one again, which is the move by hand and the way back.

**The second row is where the risk is met, and it takes work.** Those tests run the Python run loop
inside the test and move its clock. In the harness, the connector runs as a process of its own that takes the time,
the relay's answers and the printer's messages from the test, one step at a time. A test build of
the Rust connector speaks to it; the released file does not contain that part. The harness also
gives:

- **the kill points:** the test ends the process after the relay's grant and before the note, after
  the note and before the command, and after the command and before the note says it went. These are
  the tests of a second start of one print, and ending the process from outside would miss these
  moments;
- **the connector's settings of time** as values the test gives, which the random sequences shorten;
- **the job's waits and the main loop's steps in an order the test fixes,** one inside the other;
- **the check of a printer being added, held** until the test lets it go.

A count of the code found about 200 such tests. At least 69 look inside the Python run loop and must
be rewritten to look at what goes out: 20 need only the settings folder, 15 only the held check, and
34 are rewritten one by one. The others need only their shared parts changed.

The cost of a process for each restart is not measured. The harness reports it first on the
start-rule file, whose fast cases take about 15 seconds today.

The transition is safe when both connectors pass the same second and third rows.

## The order of the work

The changes to the Python connector merge first: the camera's calibration, the finished camera, then
the warnings. **The port of the connector itself starts from the result.** From then until the
Python connector is retired, a change to the connector's behaviour is made in both, in the Python one
first: it never waits for the Rust one, which follows in a piece of work of its own.

**These parts do not depend on them and can be built now,** riskiest first.
[The plan](../plans/2026-12-23-rust-connector-plan.md) cuts them into two units.

1. **The harness** that runs the start-rule tests against either connector, first with the Python
   one. The camera and the warnings change the connector and its tests meanwhile, so it merges in
   small steps.
2. **The build,** with a program that starts, reads the settings, takes the lock and reports its
   connector version. It shows that the Mac, Windows and Linux files can be made and run.
3. **The self-update,** tried on all three systems with two connector versions of that program.
4. **The connector bucket, the deploy command's part and the download addresses,** which carry that
   program. No page links to them until the Rust connector works. A deploy is not held up by them
   from the first day, as [above](#when-the-connector-version-cannot-be-had).

**These wait:** the run loop, the printer's connections (also for the report of the cipher), the
relay's client, writing the settings, and the two new abilities.

## Signing the programs for macOS and Windows, before wider release

This is another signature than [that of an update](#signing-an-update): it is for the computer's own
system, and decides which warnings a first download meets.

| | Mac | Windows |
|---|---|---|
| Route | [Apple Developer Program](https://developer.apple.com/programs/enroll/), signed and notarized | [Azure Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) |
| Price | 99 USD a year | [From 9.99 USD a month](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation), about 120 USD a year |
| An individual can have it | Yes | Yes, in the United States and Canada |
| Checks | Legal name, phone and address | Government ID with a face check, and an address that matches |
| Signs from the build with no manual step | Yes (*believed*) | Yes, it supports GitHub Actions |
| First opening | One ordinary question, "are you sure you want to open it" | **SmartScreen may still warn**, now naming the publisher, until enough people have downloaded it. No certificate avoids this |

**Only the owner can do these:**

1. Apple: turn on two-factor sign-in, enrol under the legal name, pay.
2. Microsoft: open a paid Azure subscription with an individual billing account whose name and
   address match the ID, then do the ID and face check with a phone.
3. Allow the build to use both. From then on GitHub holds signing credentials, which the build of a
   pull request must never receive.

An individual's legal name is shown to users as the publisher, with the city and state in the
Windows certificate.

## What must change elsewhere

- **The contract with the connector:** the download addresses, what is served now, the code id taken
  from the Rust connector's folder, `runtime` reading `Rust …`, and the form of an
  error's place in the code.
- **The contract with the page:** the printer connector's object says Python or Rust. The relay
  keeps it from the connector's reports, as it keeps the computer's system.
- **The front server:** serves the files, reads the list of Rust names for Sentry, gains the log's
  report of connectors, and its deploy check asks for each file.
- **The deploy command and the setup command:** the connector bucket joins the buckets they may
  touch, and the deploy command finds, stores, sends and clears connector versions.
- **The page:** the lines on **Add a printer connector** and the note on a Python connector's screen,
  both after the trial.
- **The documentation:** a new page with the lines, what a trial user sees, and moving by hand. After
  the trial, [Set up a printer](../user/pages/set-up-a-printer.md),
  [Keep the printer connector running](../user/pages/run-the-printer-connector.md) and
  [The printer connector](../user/pages/printer-connector.md) give the executable's steps.
- **The hosting guide and the deploy commands' README:** the connector bucket, the tokens a deploy
  uses, the option, and the new status. Both say today that a deploy needs Railway's token alone.
- **The connector's own sentences** that name a command give the executable's name instead.

Starting by itself when the computer starts stays outside this design.
