# deploy: PenguinSlicer's hosting commands

The settings of the hosted service that are not secret, in [settings.toml](settings.toml),
and the commands that bring Railway and Cloudflare to them, deploy a release, check it and
walk it, run from this folder: `python -m penguin_deploy setup`, `deploy --commit <commit>`,
`check`, `check-credentials` (the owner's R2 credential tried on the two buckets, which
`setup` also does before it gives Railway anything), `r2-calibration` (an agent's calibration
run of the fake of R2, on a throwaway bucket of its own) and `walk`. How and when to use them,
and what to do when something fails, is [the hosting guide](../docs/guides/hosting.md); why
it is built this way is [the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md).

Each command first checks that everything it needs is present (each variable, Railway's
command-line tool for `deploy`, the front server's environment `front/.venv` for the checks
and the walk) and stops, naming what is missing, before it changes anything. Deploying, the
deploy check and the walk need Railway's token alone: the check asks the front server's
report of its joints (`GET /health/joints`) and holds no credential, and the walk reads the
cookie key with that token.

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
(`tests/fakes.py`) and for the hosted front server as the walk meets it
(`tests/front_standin.py`), each behaviour of a stand-in marked as seen at the real service,
with where, or believed.

## The walk

After every deploy, once the deploy check passes, the deploy command runs **the walk**
(`penguin_deploy/walk.py`; `python -m penguin_deploy walk` or `make -C deploy walk` runs it
alone): the hosted service used as a signed-in user would, from who is signed in to a slice
of a tiny part downloaded and signing out, as **the test identity**, a made-up user defined
once in `front/src/penguin_front/walk_identity.py`. It reads the cookie key from the front
service's variables at Railway (one request) and has the front server's own code seal the
cookie, so it needs `make -C front install` and nothing else: no Onshape sign-in, no new
credential. The key and the cookie are never printed. It never starts a sign-in, so it
passes against the front server's reduced form (no Onshape app's identifier or secret, the
buckets on the container's own disk), where a cookie already made still signs in and
signing out and "not signed in" work as ever.

- **Target:** under 30 seconds against the hosted address when the slicer is free
  (`walk.TARGET_S`); most of it is the slice. Against the real front server and slice service
  on one machine it takes about 0.3 s with the slice service's stand-in for Orca and with the
  real Orca alike (an aarch64 Linux machine, Sat 2026-12-05), the real Orca slicing the tiny
  part in about 0.2 s. A passing walk prints two lines, its total and its three slowest steps
  among them; a walk over its target passes and says so. Nothing fails on time alone but the
  bounds against a hang.
- **Bounds** (`walk.Limits`): three minutes for its turn at the slicer (then "the slicer was
  busy", status 3, not a failure), two minutes for its slice once running, 30 s for a
  request, 45 s for a progress stream that carries nothing.
- **Statuses** of the commands: 0 done; 1 failed (a deploy, the deploy check or the walk);
  2 refused; 3 the walk not finished because the slicer was busy.

Its tests: `tests/test_walk.py` in the fast suite (each step failing, a held-back stream, a
busy slicer, a missing key, a cookie the server refuses, the key never in any output); the
walk whole against a real front server in the reduced hosted form and the real slice service
with the stand-in Orca in the joined suite (`together/tests/test_deploy_walk.py`), and with
the real Orca (`together/tests_orca/test_real_orca_deploy_walk.py`, in
`make -C together test-orca`).
