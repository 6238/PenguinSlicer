# The connector version the front server serves

This folder holds one connector version of [the printer connector as one
executable](../../delivery/connector-rust/README.md) when the front server is to serve one, and
only this file otherwise. The deploy command puts `mac`, `mac.zip`, `windows.exe`, `linux`,
`names.json`, `version.json` and its signature `version.json.minisig` here in the files it sends to
Railway, and in `waiting/` the newest one while it has no signature (in `waited/` the one it replaces), never in a checkout, and
none of them is ever committed.

To serve one from a front server on one machine, give it a folder of its own holding those six
files (what `scripts/pack.py` writes) in `PENGUIN_CONNECTOR_VERSION_DIR`.
