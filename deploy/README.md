# deploy: PenguinSlicer's hosting commands

The settings of the hosted service that are not secret, in [settings.toml](settings.toml),
and the commands that bring Railway and Cloudflare to them, deploy a release and check it,
run from this folder: `python -m penguin_deploy setup`, `deploy --commit <commit>`, `check`,
`check-credentials` (the owner's R2 credential tried on the two buckets, which `setup` also
does before it gives Railway anything) and `r2-calibration` (an agent's calibration run of
the fake of R2, on a throwaway bucket of its own). How and when to use them, and what to do
when something fails, is [the hosting guide](../docs/guides/hosting.md); why it is built this
way is [the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md).

Each command first checks that everything it needs is present (each variable, Railway's
command-line tool for `deploy`, the front server's environment `front/.venv` for the checks)
and stops, naming what is missing, before it changes anything. Deploying and the deploy
check need Railway's token alone: the check asks the front server's report of its joints
(`GET /health/joints`) and holds no credential.

**A change to `settings.toml` reaches the running containers only with a deploy of every
service.** The setup command sets variables without a deploy, and the deploy command builds
only the services whose folders changed, which `deploy/` is not one of. After a merged change
to the settings file: `python -m penguin_deploy setup`, then
`python -m penguin_deploy deploy --commit <the commit that runs> --every-service`.

The DNS zone, the hosted address and its two records are constants of the code
(`config.ZONE`, `config.HOST`, `config.DNS_NAMES`), which the settings file may only repeat.
The record of the commit each service runs is `PENGUIN_DEPLOYED_COMMIT`, written only once
Railway reports that deploy succeeded.

The commands use Python's standard library only. Their fast suite, `make -C deploy test`
(random order, its seed printed), runs them against stand-ins for Railway and Cloudflare
(`tests/fakes.py`), each behaviour of a stand-in marked as seen at the real service, with
where, or believed.
