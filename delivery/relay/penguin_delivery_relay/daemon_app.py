"""The daemon's requests to the contract's Relay: `relay.daemon_app`, a WSGI application the
front server hands every path under `/printer/` (contracts/relay-caller.md, "The daemon's
requests").

The routes and their bodies are the code as built's, kept so that an installed daemon goes
on working, with the daemon id and the group in the token in place of the pairing code:

- `POST /printer/daemon/pair` `{"code", "daemon"?, "printer_name"?, "printer_model"?}`: the
  offer of a pairing code; `200 {"token"}` once a user has typed the code, else
  `404 {"error": "not paired"}`, the same answer for every other case;
- `POST /printer/daemon/sync`, `POST /printer/daemon/jobs/<id>/ack`,
  `POST /printer/daemon/jobs/<id>/start`, `GET /printer/daemon/ping`, each with
  `Authorization: Bearer <token>`: `401 {"error": "repair"}` for a token that does not
  verify, `403 {"error": "unpaired"}` for one whose group no longer names this daemon;
- `POST /printer/daemon/telemetry`, with the token or without it: daemon telemetry
  (telemetry.py), `200 {"accepted_through": n}`;
- `GET /printer/download/<delivery>/<download>`: the sliced file of a delivery job that has
  not ended, read through the caller's sliced files; the unguessable `<download>` is its
  whole authority.

Every answer is JSON but the file; an exception that escapes is the relay's own `500`
with an error report. A store that fails is `503 {"error": "store unavailable"}`, which the
daemon tries again after its wait.
"""

import math

from flask import Flask, Response, g, jsonify, request
from werkzeug.exceptions import HTTPException

from . import telemetry as tm
from .contract import SlicedFileGone, StoreUnavailable
from .errors import (MAX_DETAIL_CHARS, error_report, exception_text, reason_text, redact,
                     report_for_code)
from .limits import Limit
from .relay import bounded_snapshot
from .service import parse_version, trace_text, version_from_agent

#: The largest request body the relay reads (as built).
MAX_REQUEST_BYTES = 64 * 1024
#: The most characters of a failure code a daemon's acknowledgement may carry.
MAX_CODE_CHARS = 80


def wire_job(job):
    """The job as the daemon receives it (as built)."""
    if not job:
        return None
    wired = {'id': job['id'], 'download_path': job['download_path'],
             'filename': job['filename'], 'created_at': job['created_at'],
             'size': job.get('size'), 'sha256': job.get('sha256'),
             'cancel': bool(job.get('cancel_requested')),
             'start_granted': job.get('start_granted_to') is not None}
    for key in ('start_granted_age_s', 'previous_start'):
        if job.get(key) is not None:
            wired[key] = job[key]
    return wired


def make_daemon_app(relay):
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = MAX_REQUEST_BYTES
    settings = relay.settings

    def version():
        return version_from_agent(request.headers.get('User-Agent'))

    def line(route, status, **fields):
        relay.log('daemon_request', route=route, status=status, daemon_version=version(),
                  **fields)

    def padded(text):
        parts = parse_version(text)
        return None if parts is None else parts + (0,) * (4 - len(parts))

    oldest = padded(settings.oldest_daemon_version)

    def outdated_refused(route, **fields):
        """A daemon below `oldest_daemon_version` is refused on every route with a token
        and on the offer; one whose version cannot be read is not (a proxy may rewrite the
        User-Agent). The fetch is not checked: its address is its whole authority, and a
        daemon refused at the sync is handed no delivery job to fetch."""
        own = padded(version())
        if oldest is None or own is None or own >= oldest:
            return None
        line(route, 403, code='outdated', **fields)
        return jsonify({'error': 'outdated', 'version': version(),
                        'oldest': settings.oldest_daemon_version}), 403

    def limited(name, key, count):
        retry = relay.limiter.hit(name, key, Limit(count, 60.0))
        if retry is None:
            return None
        response = jsonify({'error': f'Too Many Requests: {count} per 1 minute'})
        response.status_code = 429
        response.headers['Retry-After'] = str(max(1, math.ceil(retry)))
        return response

    def address():
        return request.remote_addr or 'unknown'

    def https_refused():
        if request.is_secure or settings.dev:
            return None
        return jsonify({'error': 'HTTPS required'}), 403

    def json_object():
        body = request.get_json(silent=True)
        return body if isinstance(body, dict) else {}

    def bearer():
        header = request.headers.get('Authorization', '')
        return header[len('Bearer '):].strip() if header.startswith('Bearer ') else None

    def unavailable(route, error, **fields):
        line(route, 503, error=str(error), **fields)
        return jsonify({'error': 'store unavailable'}), 503

    def gate(route, name, count):
        """(daemon, group, refusal) for a route with a token. A daemon's allowance is
        counted for its group and its daemon id, as everything else of a printer is."""
        identity = relay.read_token_and_key(bearer())
        daemon, group, which, paired_at = identity if identity else (None, None, None, None)
        refusal = limited(name, f'daemon:{group}/{daemon}' if daemon
                          else f'address:{address()}', count)
        if refusal is not None:
            line(route, 429, daemon=daemon, group=group, code='rate_limited')
            return daemon, group, refusal
        refusal = https_refused()
        if refusal is not None:
            line(route, 403, daemon=daemon, group=group, code='https_required')
            return daemon, group, refusal
        refusal = outdated_refused(route, daemon=daemon, group=group)
        if refusal is not None:
            return daemon, group, refusal
        if identity is None:
            line(route, 401, code='token_invalid')
            return None, None, (jsonify({'error': 'repair'}), 401)
        try:
            paired = relay.paired_daemon(daemon, group, paired_at)
        except StoreUnavailable as error:
            return daemon, group, unavailable(route, error, daemon=daemon, group=group)
        if not paired:
            line(route, 403, daemon=daemon, group=group, code='unpaired')
            return daemon, group, (jsonify({'error': 'unpaired'}), 403)
        relay.heard((group, daemon), request.headers.get('User-Agent'),
                    sync=route == 'sync')
        # A token under the previous key, or one that names no pairing: the sync's answer
        # hands the daemon a new one.
        g.new_token = relay.key_used(daemon, group, which, route, paired_at)
        return daemon, group, None

    def routed_path():
        """The request's path as a line may hold it: a download address cut out
        (contracts/relay-caller.md, "The log": no line holds a download address)."""
        return redact(request.path)[:MAX_DETAIL_CHARS]

    @app.before_request
    def refuse_a_large_body():
        """A body over the limit is refused before anything else is looked at."""
        if (request.content_length or 0) > MAX_REQUEST_BYTES:
            return too_large(None)
        return None

    @app.errorhandler(413)
    def too_large(_error):
        line('too_large', 413, path=routed_path(), bytes=request.content_length)
        report = report_for_code('delivery.request_too_large',
                                 detail=f'{request.content_length} bytes; at most '
                                        f'{MAX_REQUEST_BYTES} are read')
        return jsonify({'error': 'request too large', 'error_report': report}), 413

    @app.errorhandler(Exception)
    def unexpected(error):
        if isinstance(error, HTTPException):
            return jsonify({'error': error.name.lower()}), error.code
        text = f'The printer service failed: {exception_text(error)}'
        relay.log('daemon_request_failed', path=routed_path(),
                  error=exception_text(error), trace=trace_text())
        return jsonify({'error': text, 'error_report': error_report(text)}), 500

    @app.route('/printer/daemon/pair', methods=['POST'])
    def pair():
        # The address is counted first, so that an offer refused for its address counts
        # nothing toward the whole relay's sixty: one stranger offering without pause from
        # one address cannot use up every other address's offers. An offer the whole relay
        # refuses is given back to its address.
        own = f'address:{address()}'
        refusal = limited('offer_address', own, settings.offers_per_address_per_minute)
        if refusal is None:
            refusal = limited('offer', 'relay', settings.offers_per_minute)
            if refusal is not None:
                relay.limiter.give_back('offer_address', own)
        if refusal is not None:
            line('pair', 429, code='rate_limited')
            return refusal
        refusal = https_refused()
        if refusal is not None:
            line('pair', 403, code='https_required')
            return refusal
        refusal = outdated_refused('pair')
        if refusal is not None:
            return refusal
        try:
            # The daemon's former token, when it has one (`pair --fresh` keeps it until
            # the new token is collected): its proof that the daemon id it offers is its
            # own while a group's paired-printer record names it.
            token, daemon, group, why = relay.offer(json_object(),
                                                    request.headers.get('User-Agent'),
                                                    bearer(), address())
        except StoreUnavailable as error:
            return unavailable('pair', error)
        if token is None:
            # The same body whatever was wrong, so that a guesser learns nothing.
            line('pair', 404, daemon=daemon, code=why)
            return jsonify({'error': 'not paired'}), 404
        line('pair', 200, daemon=daemon, group=group)
        relay.log('token_collected', daemon=daemon, group=group)
        return jsonify({'token': token})

    @app.route('/printer/daemon/sync', methods=['POST'])
    def sync():
        daemon, group, refusal = gate('sync', 'sync', settings.syncs_per_minute)
        if refusal is not None:
            return refusal
        body = dict(json_object())
        progress = body.pop('job_progress', None)
        progress = progress if isinstance(progress, dict) else None
        # The daemon's request to be held: only `true` asks, so a daemon as built, which
        # sends no such field, is answered at once as it expects.
        hold = body.pop('hold', None) is True
        printer = (group, daemon)
        relay.engine.note_daemon(printer)
        job = relay.engine.store_status(printer, body, progress)
        relay.clear_silence(daemon, group)
        held_s = None
        if hold and relay.may_hold(printer, body, progress, job):
            job, held_s = held_wait(printer)
        try:
            # Each moment the sync brought (a collection, an end) is written before it is
            # answered; the daemon repeats a 503, and a repeated sync hands out the same job.
            relay._settle(relay.live_of_daemon(printer), strict=True)
        except StoreUnavailable as error:
            return unavailable('sync', error, daemon=daemon, group=group,
                               delivery=(job or {}).get('id'))
        kept = bounded_snapshot(body) or {}
        # The daemon's stage, cut as a failure code is: whatever a daemon sends, the line
        # stays short.
        stage = (progress or {}).get('stage')
        line('sync', 200, daemon=daemon, group=group, state=kept.get('state'),
             delivery=(job or {}).get('id'),
             stage=stage[:MAX_CODE_CHARS] if isinstance(stage, str) else None,
             held_s=held_s)
        # `holds` tells the daemon that this relay holds an idle sync it asks to be held
        # (a relay that does not say so is never asked to hold one); `stopping`, that the
        # relay is stopping for a deploy, after which the daemon waits a short random time.
        # `token`: a new token, signed with the current secret key, for a daemon whose token
        # was signed with the previous one; the daemon saves it and uses it from then on.
        answer = {'job': wire_job(job), 'holds': True, 'stopping': relay.stopping}
        if g.get('new_token'):
            answer['token'] = g.new_token
        return jsonify(answer)

    def held_wait(printer):
        """The held wait: up to `held_wait_s` on the clock, ended at once by a delivery job
        published for this printer (`(group, daemon)`), an unpairing of its group or the
        relay's stop. Returns the job to answer with (or None) and the whole seconds held. A
        job published between the sync's look and the wait's start is found by the look
        made after the wait's event is registered, so no send is missed."""
        event = relay.hold_begin(printer)
        if event is None:
            return None, None
        began = relay.clock.now()
        try:
            job = relay.engine.hand_out(printer)
            if job is None:
                relay.clock.sleep(settings.held_wait_s, event)
                job = relay.engine.hand_out(printer)
        finally:
            relay.hold_end(printer, event)
        return job, int(relay.clock.now() - began)

    @app.route('/printer/daemon/jobs/<job_id>/ack', methods=['POST'])
    def ack(job_id):
        daemon, group, refusal = gate('ack', 'daemon', settings.daemon_requests_per_minute)
        if refusal is not None:
            return refusal
        printer = (group, daemon)
        relay.engine.note_daemon(printer)
        body = json_object()
        ok = bool(body.get('ok'))
        reason = reason_text(body.get('error'))
        code = body.get('code')[:MAX_CODE_CHARS] if isinstance(body.get('code'), str) \
            else None
        detail = reason_text(body.get('detail'), MAX_DETAIL_CHARS)
        found, _number = relay.engine.finish_job(printer, job_id, ok=ok, reason=reason,
                                               error_code=code, detail=detail,
                                               fields=body.get('fields'))
        # A repeat of an acknowledgement answered 503: the engine took it the first time and
        # holds the job no more; its moment is written now.
        repeat = not found and relay.ack_unwritten(printer, job_id)
        try:
            relay._settle([job_id] if found or repeat else (), strict=found or repeat)
        except StoreUnavailable as error:
            relay.note_ack_unwritten(job_id, written=False)
            return unavailable('ack', error, daemon=daemon, group=group, delivery=job_id[:16])
        if found or repeat:
            relay.note_ack_unwritten(job_id, written=True)
            found = True
        if not found:
            line('ack', 404, daemon=daemon, group=group, delivery=job_id[:16], ok=ok,
                 code_reported=code)
            return jsonify({'error': 'unknown job'}), 404
        line('ack', 200, daemon=daemon, group=group, delivery=job_id, ok=ok,
             code_reported=code)
        return jsonify({'ok': True})

    @app.route('/printer/daemon/jobs/<job_id>/start', methods=['POST'])
    def start(job_id):
        """The start gate: the yes is written to the delivery job's record first."""
        daemon, group, refusal = gate('start', 'daemon', settings.daemon_requests_per_minute)
        if refusal is not None:
            return refusal
        relay.engine.note_daemon((group, daemon))
        instance = json_object().get('instance')
        instance = instance if isinstance(instance, str) else ''
        try:
            outcome = relay.start_gate((group, daemon), job_id, instance)
        except StoreUnavailable as error:
            return unavailable('start', error, daemon=daemon, group=group, delivery=job_id)
        status = {'unknown': 404, 'no_instance': 400}.get(outcome, 200)
        line('start', status, daemon=daemon, group=group, delivery=job_id[:16],
             outcome=outcome)
        if outcome == 'unknown':
            return jsonify({'error': 'unknown job'}), 404
        if outcome == 'no_instance':
            return jsonify({'error': 'the start gate needs the daemon process to name '
                                     'itself',
                            'error_report': report_for_code(
                                'delivery.start_without_instance',
                                detail=f'instance {instance!r:.80}')}), 400
        return jsonify({'start': outcome == 'start', 'outcome': outcome})

    @app.route('/printer/daemon/telemetry', methods=['POST'])
    def telemetry():
        """Daemon telemetry (telemetry.py): a token is optional, and when there is one it
        must verify, name the body's daemon and be the paired daemon's. Not refused for an
        outdated daemon: telemetry is what shows why an old daemon fails."""
        data = request.get_data(cache=True)
        if len(data) > tm.MAX_BODY_BYTES:
            line('telemetry', 400, code='too_large', bytes=len(data))
            return jsonify({'error': 'request too large'}), 400
        try:
            parsed = request.get_json(silent=True)
        except RecursionError:
            parsed = None                   # JSON nested deeper than the parser goes
        try:
            daemon, boot, head, reports = tm.parse(parsed)
        except tm.BadRequest as error:
            line('telemetry', 400, code='bad_request', error=str(error))
            return jsonify({'error': str(error)}), 400
        token = bearer()
        identity = relay.read_token_and_key(token) if token else None
        named = identity is not None and identity[0] == daemon
        group = identity[1] if named else None
        retry = relay.telemetry.limited(named, daemon, address(), group=group)
        if retry is not None:
            line('telemetry', 429, daemon=daemon if named else None, group=group,
                 code='rate_limited')
            response = jsonify({'error': 'rate limited'})
            response.status_code = 429
            response.headers['Retry-After'] = str(retry)
            return response
        refusal = https_refused()
        if refusal is not None:
            line('telemetry', 403, code='https_required')
            return refusal
        if token and not named:
            line('telemetry', 401, code='token_invalid')
            return jsonify({'error': 'repair'}), 401
        if named:
            try:
                paired = relay.paired_daemon(daemon, group, identity[3])
            except StoreUnavailable as error:
                return unavailable('telemetry', error, daemon=daemon, group=group)
            if not paired:
                line('telemetry', 403, daemon=daemon, group=group, code='unpaired')
                return jsonify({'error': 'unpaired'}), 403
            relay.heard((group, daemon), request.headers.get('User-Agent'))
        through = relay.telemetry.take(daemon=daemon, boot=boot, head=head, reports=reports,
                                       group=group, address=address())
        line('telemetry', 200, daemon=daemon, group=group, verified=named,
             reports=len(reports), accepted_through=through)
        return jsonify({'accepted_through': through})

    @app.route('/printer/daemon/ping')
    def ping():
        daemon, group, refusal = gate('ping', 'daemon', settings.daemon_requests_per_minute)
        if refusal is not None:
            return refusal
        line('ping', 200, daemon=daemon, group=group)
        return jsonify(relay.engine.ping((group, daemon)))

    @app.route('/printer/download/<delivery_id>/<download>')
    def fetch(delivery_id, download):
        refusal = limited('download', f'address:{address()}',
                          settings.downloads_per_address_per_minute)
        if refusal is not None:
            line('download', 429, code='rate_limited')
            return refusal
        try:
            delivery = relay.find_download(delivery_id)
        except StoreUnavailable as error:
            return unavailable('download', error)
        if (delivery is None or not relay.same_download(delivery, download)
                or delivery.ended is not None):
            line('download', 404, code='file_unknown')
            return jsonify({'error': 'File not found or expired'}), 404
        record = delivery.record
        try:
            reader = relay.sliced_files.open(delivery.sender_key, record['slice'])
        except SlicedFileGone as error:
            relay.fetch_gone(delivery, error)
            line('download', 404, daemon=delivery.daemon, group=delivery.group,
                 delivery=delivery.id, slice=record['slice'], code='sliced_file_gone')
            return jsonify({'error': 'File not found or expired'}), 404
        except StoreUnavailable as error:
            return unavailable('download', error, delivery=delivery.id)
        line('download', 200, daemon=delivery.daemon, group=delivery.group,
             delivery=delivery.id, slice=record['slice'], size_bytes=reader.size_bytes)

        def pieces():
            try:
                for piece in reader.chunks():
                    yield piece
            finally:
                reader.close()

        response = Response(pieces(), mimetype='application/octet-stream',
                            direct_passthrough=True)
        response.headers['Content-Length'] = str(reader.size_bytes)
        # The name is quoted and escaped, with control characters left out, so that no name
        # can break the header (Werkzeug adds `filename*` for a name beyond ASCII).
        name = ''.join(ch for ch in record['file'] if ch >= ' ' and ch != '\x7f')
        response.headers.set('Content-Disposition', 'attachment', filename=name)
        return response

    return app
