"""The deploy command's walk with the real Orca: the tiny part (deploy/penguin_deploy/walk.py,
`walk_part`) sliced by the pinned Orca through the real front server and slice service, as
after every deploy. It shows that the real Orca slices the walk's part with the first profile
of the default configuration, and how long the walk takes when Orca is real, which is most
of the walk's time against the hosted address (its target, `walk.TARGET_S`)."""

import os
import sys

from joined.paths import FRONT, ROOT

sys.path.insert(0, str(ROOT / "deploy"))

from penguin_deploy import walk as walk_module  # noqa: E402


def test_the_walk_with_the_real_orca(front_server):
    said = []
    walk = walk_module.Walk(
        front_server.url, read_key=lambda: front_server.cookie_key,
        make_cookie=walk_module.front_cookie_maker(dict(os.environ), front=FRONT),
        say=said.append)
    status = walk.run()
    assert status == walk_module.PASSED, "\n".join(said)
    # The figures, for the record (printed with -s; the run prints its slowest tests).
    print("\n" + "\n".join(said))
    print("\n".join(f"  {s.name:<15}{s.seconds:6.2f} s  {s.what}" for s in walk.steps))
