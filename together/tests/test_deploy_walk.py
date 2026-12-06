"""The deploy command's walk (deploy/penguin_deploy/walk.py), run whole against a real front
server in the reduced hosted form production runs in until the owner's values exist (an
`https` address, no Onshape app's identifier or secret, no development identity, the buckets
as folders on its own disk), over the run's shared real slice service with its stand-in
Orca; the test identity's cookie made by the front server's own code
(`python -m penguin_front.walk_identity`, in the front server's environment) with the front
server's cookie key.

What it shows that no faster test can: that the walk's requests, written against the
contract and a stand-in front server in `deploy/`'s suite, are the ones the real front
server and slice service accept and answer as the walk expects, end to end, in the form that
is hosted tonight (the hosted cookie's name, the wizard's mark and origin checked, signing out
and "not signed in" with no sign-in possible); and that a cookie made by the front server's
code in a process of its own opens in the running front server. It has a front server of its
own, since the hosted form is not the shared one's; it stops no server.

The walk is a command of `deploy/`, on Python's standard library: this test imports it from
the checkout, the one module of another project the joined suite imports.
"""

import os
import sys

from joined.browser import WIZARD_DIST
from joined.paths import FRONT, ROOT
from joined.servers import FrontServer

sys.path.insert(0, str(ROOT / "deploy"))

from penguin_deploy import walk as walk_module  # noqa: E402

#: The address the front server believes it has: `https`, so it runs in its hosted form,
#: while the test reaches it over loopback.
HOSTED = "https://penguinslicer.invalid"


def test_the_walk_passes_against_the_reduced_hosted_front_server(tmp_path, shared_slice_service):
    front = FrontServer(tmp_path / "front", shared_slice_service.url, wizard_dist=WIZARD_DIST,
                        env={"PENGUIN_DEV_IDENTITY": "", "PENGUIN_BASE_URL": HOSTED})
    said = []
    try:
        front.start()
        reduced = front.running.events("reduced_form")
        walk = walk_module.Walk(
            front.url, hosted=True, origin=HOSTED, read_key=lambda: front.cookie_key,
            make_cookie=walk_module.front_cookie_maker(dict(os.environ), front=FRONT),
            say=said.append)
        status = walk.run()
    finally:
        front.close()
    # Reduced as production is tonight: no sign-in can be made, the buckets on its own disk.
    assert {line["what"] for line in reduced} == {"sign_in", "buckets"}
    assert status == walk_module.PASSED, "\n".join(said)
    assert [step.name for step in walk.steps] == list(walk_module.STEPS)
    assert len(said) == 2 and said[0].startswith("walk: passed in ")
    mark = next(step for step in walk.steps if step.name == "mark")
    assert mark.what == "refused without the wizard's mark"
    # The slice job is the test identity's: the slice service holds it under its user key.
    asked = shared_slice_service.request("GET", f"/slices/{walk.slice_id}",
                                         user_key="penguinslicer-walk")
    assert asked.status_code == 200
