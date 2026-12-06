# deploy: PenguinSlicer's hosting commands

The settings of the hosted service that are not secret, in [settings.toml](settings.toml),
and the three commands that bring Railway and Cloudflare to them, deploy a release and check
it: `python -m penguin_deploy setup`, `deploy --commit <commit>` and `check`, run from this
folder. How and when to use them, and what to do when something fails, is
[the hosting guide](../docs/guides/hosting.md); why it is built this way is
[the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md).

The commands use Python's standard library only. Their fast suite, `make -C deploy test`,
runs them against stand-ins for Railway and Cloudflare (`tests/fakes.py`), each behaviour of
a stand-in marked as seen at the real service, with where, or believed.
