"""`python -m together.relay_server`: the relay on its own, for trying printer delivery by
hand on one machine.

    python -m together.relay_server --port 8787 --state /tmp/pd-state

It serves the contract's Relay in development mode (the connector's requests over plain HTTP)
on 127.0.0.1 only, behind the stand-in caller (together/caller.py): every request is the one
user of the one group, and the slice `sample` names the sliced file `--file` (the
placeholder sample by default). The page's printer requests are under `/api/printer`, as
the page's contract has them; the connector's are under `/printer/`. The relay's records are
kept in `--state` (a scratch folder by default, removed at the stop), and its lines go to
the terminal. A fresh secret key is made at each start, so a connector paired against an
earlier run is told to pair again. Ctrl-C stops it. Never use it for a real shop: it signs
in everyone as one user. See "Try it on one machine" in delivery/README-details.md.
"""

import argparse
import os
import shutil
import sys
import tempfile
import time

from werkzeug.serving import WSGIRequestHandler, make_server

from together.caller import RealClock, StandInCaller, by_hand_log

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample_part.gcode.3mf')


class QuietRequestHandler(WSGIRequestHandler):
    """No access log: a download path carries the delivery job's download secret, a bearer
    credential, and werkzeug would print it on every download."""

    def log_request(self, *args, **kwargs):
        pass


def build(state, sliced_path, *, out=sys.stdout, clock=None):
    """The stand-in caller and its log; `clock` is the front server's clock (a test's fake),
    the time of day by default."""
    lines = by_hand_log(out)

    def log(component, event, fields):
        lines(component, event, dict(fields, at=time.strftime('%H:%M:%S')))

    return StandInCaller(store_root=state, sliced_path=sliced_path,
                         clock=clock or RealClock(time.time), log=log)


def main(argv=None, *, out=sys.stdout):
    parser = argparse.ArgumentParser(prog='python -m together.relay_server',
                                     description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', type=int, default=8787,
                        help='the port on 127.0.0.1 (default 8787; 0 lets the system pick)')
    parser.add_argument('--file', default=SAMPLE,
                        help='the sliced file the slice `sample` names')
    parser.add_argument('--state', default=None,
                        help="the folder of the relay's records (default: a scratch folder, "
                             'removed at the stop)')
    args = parser.parse_args(argv)
    scratch = None
    state = args.state
    if state is None:
        state = scratch = tempfile.mkdtemp(prefix='penguin-delivery-state-')
    caller = build(state, os.path.abspath(args.file), out=out).start()
    server = make_server('127.0.0.1', args.port, caller.app, threaded=True,
                         request_handler=QuietRequestHandler)
    print(f'relay listening at http://127.0.0.1:{server.server_port} (development mode, one '
          'stand-in user); Ctrl-C stops it', file=out, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        caller.stop()
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)
        print('stopped', file=out, flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
