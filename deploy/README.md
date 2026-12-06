# deploy: PenguinSlicer's hosting commands

The settings of the hosted service that are not secret, in [settings.toml](settings.toml),
and the four commands that bring Railway and Cloudflare to them, deploy a release, check it
and walk it: `python -m penguin_deploy setup`, `deploy --commit <commit>`, `check` and
`walk`, run from this folder. How and when to use them, and what to do when something fails,
is [the hosting guide](../docs/guides/hosting.md); why it is built this way is
[the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md).

The commands use Python's standard library only. Their fast suite, `make -C deploy test`,
runs them against stand-ins for Railway and Cloudflare (`tests/fakes.py`) and for the hosted
front server as the walk meets it (`tests/front_standin.py`), each behaviour of a stand-in
marked as seen at the real service, with where, or believed.

## The walk

After every deploy, once the deploy check passes, the deploy command runs **the walk**
(`penguin_deploy/walk.py`; `python -m penguin_deploy walk` or `make -C deploy walk` runs it
alone): the hosted service used as a signed-in user would, from who is signed in to a slice
of a tiny part downloaded and signing out, as **the test identity**, a made-up user defined
once in `front/src/penguin_front/walk_identity.py`. It reads the cookie key from the front
service's variables at Railway (one request) and has the front server's own code seal the
cookie, so it needs `make -C front install` and nothing else: no Onshape sign-in, no new
credential. The key and the cookie are never printed.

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
walk whole against the real front server and slice service with the stand-in Orca in the
joined suite (`together/tests/test_deploy_walk.py`), and with the real Orca
(`together/tests_orca/test_real_orca_deploy_walk.py`, in `make -C together test-orca`).
