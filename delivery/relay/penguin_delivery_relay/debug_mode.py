"""TEMPORARY: the relay's half of the printer connector's debug mode, for the calibration of the
printer's camera (docs/specs/2026-12-22-printer-camera-design.md, "The debug mode"). It is taken
out when the calibration ends.

It passes test scripts from the holder of a production credential to one printer connector
whose person started it with `--debug-mode`, and each result back. Everything is in this
relay's memory: nothing is written to the store, and a line holds ids, a script's name and
sizes, never a script, its output or a file.

- The connector's request, `POST /printer/connector/debug` with its token
  (connector_app.py), names its session; the answer gives the key's public half and the script
  waiting for that session. A result is taken only for a script given to that session.
- The operator's request, `POST /printer/debug`, is signed. `verify(message, signature)` and
  `public_key` are the front server's to set (its connector_debug.py), which makes them from
  the cookie key; while they are not set, both routes answer as if they were not
  there. No page, cookie or token opens the operator's route.

The connector checks each script's own signature itself, so a fault here runs nothing there.
"""

import json
import re
import threading

#: The largest body of a connector's request that brings a result, of one that brings none, and
#: of the operator's.
MAX_RESULT_BYTES = 6_500_000
MAX_ASK_BYTES = 4_096
MAX_OPERATOR_BYTES = 100_000
#: How far the operator's clock may be from the relay's.
SIGNED_WITHIN_S = 120.0
#: A session not heard for this long is gone (longer than the longest script), and a result is
#: kept this long.
SESSION_KEPT_S = 420.0
RESULT_KEPT_S = 900.0
#: The most results in memory.
MAX_RESULTS = 4
RUN_RE = re.compile(r'r[0-9a-f]{16}')
SESSION_RE = re.compile(r'[0-9a-f]{32}')
PRINTER_RE = re.compile(r'p[0-9a-f]{16}')
NAME_RE = re.compile(r'[a-z0-9][a-z0-9-]{0,39}')
OUTCOMES = frozenset({'ended', 'time_limit', 'too_much_output', 'stopped', 'debug_mode_over',
                      'refused', 'not_run'})
#: What a script's request carries for the connector, which checks its signature over them.
RUN_KEYS = ('run', 'printer', 'name', 'time_limit_s', 'script', 'signature')


class DebugMode:
    def __init__(self, clock, log):
        self.clock, self.log = clock, log
        self.public_key = None              # its 64 hexadecimal digits
        self.verify = None
        self._lock = threading.Lock()
        self._sessions = {}                 # (group, connector) -> a session
        self._runs = {}                     # run id -> its record
        self._used = {}                     # an operator's request's nonce -> when

    @property
    def on(self):
        return self.public_key is not None and self.verify is not None

    def _forget_old(self):
        now = self.clock.now()
        for key in [k for k, s in self._sessions.items() if now - s['heard'] > SESSION_KEPT_S]:
            del self._sessions[key]
        for run in [r for r, record in self._runs.items()
                    if now - record['at'] > RESULT_KEPT_S]:
            del self._runs[run]
        for nonce in [n for n, at in self._used.items() if now - at > 2 * SIGNED_WITHIN_S]:
            del self._used[nonce]

    # -- the connector -----------------------------------------------------------------------

    def expects_result(self, own):
        """Whether a script was given to this connector and has no result yet: only then is a
        large body read from it."""
        with self._lock:
            return any(r['own'] == own and r['state'] == 'given' for r in self._runs.values())

    def heard(self, own, body):
        """A connector's request; its answer, or None for one of another form."""
        session = body.get('session')
        if not isinstance(session, str) or not SESSION_RE.fullmatch(session):
            return None
        with self._lock:
            self._forget_old()
            if 'result' in body:
                return {'taken': self._take(own, session, body['result'])}
            ends = body.get('ends_in_s')
            printers = body.get('printers')
            self._sessions[own] = {
                'session': session, 'heard': self.clock.now(),
                'ends_in_s': ends if isinstance(ends, int) else None,
                'printers': [p for p in printers[:10]
                             if isinstance(p, str) and PRINTER_RE.fullmatch(p)]
                if isinstance(printers, list) else []}
            answer = {'key': self.public_key}
            for record in self._runs.values():
                if record['own'] == own and record['session'] == session \
                        and record['state'] in ('waiting', 'given'):
                    record['state'] = 'given'
                    answer['run'] = record['run']
                    break
            return answer

    def _take(self, own, session, result):
        record = self._runs.get(result.get('run')) if isinstance(result, dict) \
            and isinstance(result.get('run'), str) else None
        if record is None or record['own'] != own or record['session'] != session \
                or record['state'] != 'given':
            return False
        record.update(state='done', result=result, at=self.clock.now())
        record['run'] = {'run': record['run']['run'], 'name': record['run']['name']}
        outcome = result.get('outcome')
        files = result.get('files')
        self.log('debug_script_result', group=own[0], connector=own[1], run=record['run']['run'],
                 outcome=outcome if isinstance(outcome, str) and outcome in OUTCOMES else 'other',
                 files=len(files) if isinstance(files, list) else 0)
        return True

    # -- the operator ------------------------------------------------------------------------

    def request(self, data, signature):
        """(status, answer) of the operator's request, `data` its body as sent. None when it is
        not signed, is too old, or came before: the route then answers as if it were not
        there."""
        try:
            signed = self.on and self.verify(b'penguinslicer debug request\n' + data,
                                             bytes.fromhex(signature or ''))
            body = json.loads(data) if signed else None
        except (ValueError, RecursionError):
            return None
        at, nonce = (body.get('at'), body.get('nonce')) if isinstance(body, dict) else (0, None)
        if not isinstance(at, (int, float)) or not isinstance(nonce, str) or not 16 <= len(nonce) <= 64 \
                or not abs(self.clock.now() - at) <= SIGNED_WITHIN_S:
            return None
        with self._lock:
            self._forget_old()
            if nonce in self._used:
                return None
            self._used[nonce] = self.clock.now()
            act = {'list': self._list, 'send': self._send, 'result': self._result}.get(
                body.get('do') if isinstance(body.get('do'), str) else None)
            return act(body) if act is not None else (400, {'error': 'not a request it reads'})

    def _list(self, _body):
        now = self.clock.now()
        return 200, {'connectors': [
            {'group': own[0], 'connector': own[1], 'session': s['session'],
             'printers': s['printers'], 'heard_s_ago': round(now - s['heard'], 1),
             'ends_in_s': s['ends_in_s']} for own, s in self._sessions.items()]}

    def _send(self, body):
        """Hold a script for the connector named, which must have named this very session."""
        run = body.get('script')
        run = {key: run.get(key) for key in RUN_KEYS} if isinstance(run, dict) else {}
        if not all(isinstance(run.get(key), str) for key in RUN_KEYS if key != 'time_limit_s') \
                or not RUN_RE.fullmatch(run['run']) or not NAME_RE.fullmatch(run['name']) \
                or run['run'] in self._runs:
            return 400, {'error': 'not a script it reads'}
        own = next((key for key, s in self._sessions.items() if key[1] == body.get('connector')
                    and s['session'] == body.get('session')), None)
        if own is None:
            return 409, {'error': 'that printer connector is not in debug mode'}
        if any(r['own'] == own and r['state'] != 'done' for r in self._runs.values()):
            return 409, {'error': 'a script is already waiting or running there'}
        done = [name for name, r in self._runs.items() if r['state'] == 'done']
        for name in done[:max(0, len(done) - MAX_RESULTS + 1)]:
            del self._runs[name]
        self._runs[run['run']] = {'own': own, 'session': body['session'], 'run': run,
                                  'state': 'waiting', 'at': self.clock.now(), 'result': None}
        self.log('debug_script_sent', group=own[0], connector=own[1], run=run['run'],
                 name=run['name'], printer=run['printer'] if PRINTER_RE.fullmatch(run['printer'])
                 else None, characters=len(run['script']))
        return 200, {'run': run['run']}

    def _result(self, body):
        """A script's state and, once it ended, its result; `forget` drops it from memory."""
        record = self._runs.get(body.get('run')) if isinstance(body.get('run'), str) else None
        if record is None:
            return 404, {'error': 'no such script'}
        if body.get('forget') is True:
            del self._runs[body['run']]
            return 200, {'state': 'forgotten'}
        return 200, {'state': record['state'], 'result': record['result']}
