"""The test identity: the made-up user the walk signs in as after every deploy
(docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying, checking"; the walk
is `deploy/penguin_deploy/walk.py`). Defined here, once, so that the front server's own code
makes its cookie and the command that reads the log bucket can name its lines.

A sign-in is only the cookie, sealed with the cookie key; the front server keeps no session.
So whoever holds the cookie key can sign in as anyone, and always could. The walk uses that
for this made-up user alone: it reads the cookie key at Railway, runs this module in the
front server's environment with the key on its standard input, and is given the cookie on
the standard output. Nothing is added to the front server for it: no route, no setting, no
secret, and the front server treats the test identity as any other user.

Why no real user can be the test identity:

- Its user id is `penguinslicer-walk`. Onshape's ids of users, companies and classrooms are 24
  lowercase hexadecimal digits (a MongoDB object id): the stand-in for Onshape
  (`tests/onshape_standin.py`) holds `5f1e0c2a9b3d4e6f7a8b9c0d` from the calibration's shapes,
  the contract's examples and PenguinCAM's test bed have the same form. An id with letters
  past `f` and hyphens can never be one of them.
- Its one group is `penguinslicer-walk-group`, of the same non-Onshape form. A real user's
  groups are their companies and classrooms, or their own Onshape id for a group of one, and
  the front server accepts a group only when the cookie lists it: no real cookie can list
  this one, so no real user can act for it, and the test identity can act for no real group.
- Its Onshape tokens are made up, marked `NOT-AN-ONSHAPE-TOKEN` so that they can never be
  mistaken for real ones. Nothing uses them before phase 4; a call to Onshape with one is
  refused by Onshape.

    printf '%s' "$KEY" | python -m penguin_front.walk_identity --hosted
    -> {"cookie_name": "__Host-penguinslicer", "cookie": "...", "user": {...}, "groups": [...]}

The key is read from the standard input and never printed or written; a key that is absent
stops the command with status 2 and a sentence that does not hold it.
"""

import argparse
import json
import sys
import time

from .cookie import COOKIE_NAME, CookieKey, Identity, cookie_name

#: The test identity's user id, which is also its user key.
USER_ID = "penguinslicer-walk"
#: Its name, as `GET /api/me` answers it: what it is, in plain words.
USER_NAME = "PenguinSlicer's deploy walk (a made-up user, not a person)"
#: Its one group, which no real user can belong to.
GROUP_ID = "penguinslicer-walk-group"
GROUP_NAME = "The deploy walk's own group (made up)"
#: The mark every made-up token carries.
TOKEN_MARK = "NOT-AN-ONSHAPE-TOKEN"
#: How long the made-up tokens claim to last, as Onshape's access tokens do (an hour): only so
#: that the cookie carries what a real one carries.
TOKEN_LIFETIME_S = 3_600


def identity(now):
    """The test identity's `Identity`, last used at `now`, with made-up tokens, and its groups
    read at `now`, so that the walk never asks Onshape for them."""
    now = int(now)
    return Identity(USER_ID, USER_NAME, ((GROUP_ID, GROUP_NAME),),
                    {"access": f"{TOKEN_MARK}-access-made-up-by-the-deploy-walk",
                     "refresh": f"{TOKEN_MARK}-refresh-made-up-by-the-deploy-walk",
                     "expires_at": now + TOKEN_LIFETIME_S}, now, now)


def is_test_identity(user_key=None, group=None):
    """Whether a log line's user key or group is the test identity's."""
    return user_key == USER_ID or group == GROUP_ID


def sealed(key_text, now, hosted):
    """(the cookie's name, the cookie) of the test identity, sealed with the cookie key as the
    front server seals every sign-in (`CookieKey.seal_fitted`)."""
    name = cookie_name(hosted, COOKIE_NAME)
    value, _kept = CookieKey(key_text).seal_fitted(identity(now), name)
    return name, value


def main(argv=None, *, stdin=None, stdout=None, stderr=None, clock=time.time):
    parser = argparse.ArgumentParser(prog="python -m penguin_front.walk_identity",
                                     description="the test identity's cookie, for the walk")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--hosted", action="store_true",
                       help="the cookie of a hosted front server (an https address)")
    where.add_argument("--local", action="store_true",
                       help="the cookie of a front server on one machine")
    args = parser.parse_args(argv)
    stdin, stdout, stderr = stdin or sys.stdin, stdout or sys.stdout, stderr or sys.stderr
    key = stdin.read().strip()
    if not key:
        print("walk_identity: no cookie key on the standard input", file=stderr)
        return 2
    name, value = sealed(key, clock(), args.hosted)
    print(json.dumps({"cookie_name": name, "cookie": value,
                      "user": {"id": USER_ID, "name": USER_NAME},
                      "groups": [{"id": GROUP_ID, "name": GROUP_NAME}]}), file=stdout)
    return 0


if __name__ == "__main__":  # pragma: no cover - the module run as a command
    sys.exit(main())
