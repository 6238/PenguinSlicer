"""The deploy command's walk (deploy/penguin_deploy/walk.py), run whole against the run's
shared real front server and real slice service with its stand-in Orca, as it runs against
the hosted address after every deploy, the test identity's cookie made by the front
server's own code (`python -m penguin_front.walk_identity` in the front server's
environment) with the front server's cookie key.

What it shows that no faster test can: that the walk's requests, written against the
contract and a stand-in front server in `deploy/`'s suite, are the ones the real front
server and slice service accept and answer as the walk expects, end to end, and that a
cookie made by the front server's code in a process of its own opens in the running front
server. It stops neither server, so it uses the shared ones.

The walk is a command of `deploy/`, on Python's standard library: this test imports it from
the checkout, the one module of another project the joined suite imports.
"""

import os
import sys

from joined.paths import FRONT, ROOT

sys.path.insert(0, str(ROOT / "deploy"))

from penguin_deploy import walk as walk_module  # noqa: E402


def test_the_walk_passes_against_the_real_servers(shared_front, shared_slice_service):
    said = []
    walk = walk_module.Walk(
        shared_front.url, read_key=lambda: shared_front.cookie_key,
        make_cookie=walk_module.front_cookie_maker(dict(os.environ), front=FRONT),
        say=said.append)
    status = walk.run()
    assert status == walk_module.PASSED, "\n".join(said)
    assert [step.name for step in walk.steps] == list(walk_module.STEPS)
    assert len(said) == 2 and said[0].startswith("walk: passed in ")
    # On one machine the front server checks no wizard's mark, and the walk says so.
    mark = next(step for step in walk.steps if step.name == "mark")
    assert mark.what.startswith("not checked")
    # The slice job is the test identity's: the slice service holds it under its user key.
    asked = shared_slice_service.request("GET", f"/slices/{walk.slice_id}",
                                         user_key="penguinslicer-walk")
    assert asked.status_code == 200
