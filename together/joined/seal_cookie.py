"""Seal a front server's cookie for a user of the development group, run with the front
server's own Python (`FrontServer.second_user_cookie`):

    <front's python> -I seal_cookie.py <user id> <user name>   < the cookie key

The cookie key comes on standard input, never as an argument, and the sealed cookie is
printed. Only the joined suite uses this, for a second user beside the development
identity; it is the front server's own sealing, so the front server reads the cookie as one
of its own."""

import sys
import time

from penguin_front.cookie import CookieKey, Identity


def main(argv):
    user_id, user_name = argv
    key = sys.stdin.read()
    identity = Identity(user_id, user_name, (("dev-group", "Development Group"),), None,
                        int(time.time()))
    print(CookieKey(key).seal(identity))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
