"""The connector's requests to the contract's Relay: `relay.connector_app`, a WSGI application the
front server hands every path under `/printer/` (contracts/relay-caller.md, "The connector's
requests").

The routes and their bodies are the code as built's, kept so that an installed connector goes
on working, with the connector id and the group in the token in place of the pairing code:

- `POST /printer/connector/pair` `{"code", "connector"?, "printer_name"?, "printer_model"?}`: the
  offer of a pairing code; `200 {"token"}` once a user has typed the code, else
  `404 {"error": "not paired"}`, the same answer for every other case;
- `POST /printer/connector/sync`, `POST /printer/connector/jobs/<id>/ack`,
  `POST /printer/connector/jobs/<id>/start`, `GET /printer/connector/ping`, each with
  `Authorization: Bearer <token>`: `401 {"error": "repair"}` for a token that does not
  verify, `403 {"error": "unpaired"}` for one whose group no longer names this connector;
- `POST /printer/connector/telemetry`, with the token or without it: connector telemetry
  (telemetry.py), `200 {"accepted_through": n}`;
- `GET /printer/download/<delivery>/<download>`: the sliced file of a delivery job that has
  not ended, read through the caller's sliced files; the unguessable `<download>` is its
  whole authority.

Every answer is JSON but the file; an exception that escapes is the relay's own `500`
with an error report. A store that fails is `503 {"error": "store unavailable"}`, which the
connector tries again after its wait. Every answer lists the relay's abilities in the header
`X-PenguinSlicer-Abilities` (abilities.py), and every request's header is read as the
connector's own; no connector is refused for its code id or its abilities. Every
`connector_request` line, and every line of connector telemetry, carries the connector's
code id and build time as its User-Agent gives them (`code_from_agent`).
"""

import json
import math
import unicodedata

from flask import Flask, Response, g, jsonify, request
from werkzeug.exceptions import HTTPException

from . import abilities
from . import printer_reading
from . import telemetry as tm
from .contract import SlicedFileGone, StoreUnavailable
from .errors import (MAX_DETAIL_CHARS, error_report, exception_text, reason_text, redact,
                     report_for_code)
from .limits import Limit, address_key
from .relay import bounded_snapshot, snapshot_values
from .service import code_from_agent, trace_text

#: The largest request body the relay reads on every route but telemetry, which reads its
#: own limits (telemetry.py).
MAX_REQUEST_BYTES = 65_536
#: The largest body of the connector's answer for a printer's three values.
MAX_PRINTER_VALUES_BYTES = 1_024
#: The most characters of a failure code a connector's acknowledgement may carry.
MAX_CODE_CHARS = 80
#: The most characters of the name a connector's acknowledgement gives its file on the printer.
MAX_PRINTER_FILE_CHARS = 255


def printer_file_refusal(value):
    """Why the acknowledgement's `printer_file` is not kept, or None when it is a plain name:
    a text of 1 to MAX_PRINTER_FILE_CHARS characters with no `/`, `\\` or control character.
    The relay checks nothing more: the rule that makes the name is the connector's alone."""
    if not isinstance(value, str):
        return 'not a text'
    if not value:
        return 'empty'
    if len(value) > MAX_PRINTER_FILE_CHARS:
        return 'too long'
    if '/' in value or '\\' in value:
        return 'holds a folder'
    if any(unicodedata.category(ch) == 'Cc' for ch in value):
        return 'holds a control character'
    return None


def wire_job(job, chooses_source=False):
    """The job as the connector receives it (as built). `print_from`, the filament source
    the send named, only to a connector that lists `filament_sources` (`chooses_source`);
    left out, the connector prints from the external spool, which is all a send to any
    other connector can name."""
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
    if chooses_source and isinstance(job.get('print_from'), dict):
        wired['print_from'] = dict(job['print_from'])
    return wired


def make_connector_app(relay):
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = MAX_REQUEST_BYTES
    settings = relay.settings

    def code():
        """The connector's code id and build time, from this request's User-Agent."""
        return code_from_agent(request.headers.get('User-Agent'))

    def line(route, status, **fields):
        relay.log('connector_request', route=route, status=status, **code(), **fields)

    def theirs():
        """The abilities the connector lists in this request (none without the header)."""
        return abilities.parse(request.headers.get(abilities.HEADER))

    @app.after_request
    def ours(response):
        """Every answer, a refusal or the sliced file alike, lists the relay's abilities."""
        response.headers[abilities.HEADER] = abilities.write(abilities.RELAYS)
        return response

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

    def counted():
        """The address as the limits counted by address count it (an IPv6 one by its
        /64)."""
        return address_key(address())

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
        """(connector, group, refusal) for a route with a token. A connector's allowance is
        counted for its group and its connector id, as everything else of a printer is."""
        identity = relay.read_token_and_key(bearer())
        connector, group, which, paired_at = identity if identity else (None, None, None, None)
        refusal = limited(name, f'connector:{group}/{connector}' if connector
                          else f'address:{counted()}', count)
        if refusal is not None:
            line(route, 429, connector=connector, group=group, code='rate_limited')
            return connector, group, refusal
        if identity is None:
            line(route, 401, code='token_invalid')
            return None, None, (jsonify({'error': 'repair'}), 401)
        try:
            paired = relay.paired_connector(connector, group, paired_at)
        except StoreUnavailable as error:
            return connector, group, unavailable(route, error, connector=connector, group=group)
        if not paired:
            line(route, 403, connector=connector, group=group, code='unpaired')
            return connector, group, (jsonify({'error': 'unpaired'}), 403)
        relay.heard((group, connector), request.headers.get('User-Agent'), theirs(),
                    sync=route == 'sync')
        # A token under the previous key, or one that names no pairing: the sync's answer
        # hands the connector a new one.
        g.new_token = relay.key_used(connector, group, which, route, paired_at)
        return connector, group, None

    def routed_path():
        """The request's path as a line may hold it: a download address cut out
        (contracts/relay-caller.md, "The log": no line holds a download address)."""
        return redact(request.path)[:MAX_DETAIL_CHARS]

    @app.before_request
    def refuse_a_large_body():
        """A body over the limit is refused before anything else is looked at. Telemetry
        decides its own limit from its token before it reads its body."""
        if request.endpoint == 'telemetry':
            return None
        if (request.content_length or 0) > MAX_REQUEST_BYTES:
            return too_large(None)
        return None

    @app.before_request
    def hold_what_a_sync_names():
        """The serial number and the addresses a sync's body names are in hand
        (`values_in_hand`) until its request is answered, its failure's line included: the
        error handler runs before the teardown that lets them go."""
        if request.endpoint == 'sync':
            g.values_token = relay.hold_values(snapshot_values(request.get_json(silent=True)))
        return None

    @app.teardown_request
    def let_go_of_what_a_sync_named(_error):
        token = g.pop('values_token', None)
        if token is not None:
            relay.release_values(token)

    @app.errorhandler(413)
    def too_large(_error):
        line('too_large', 413, path=routed_path(), bytes=request.content_length,
             code='delivery.request_too_large')
        report = report_for_code('delivery.request_too_large',
                                 detail=f'{request.content_length} bytes; at most '
                                        f'{MAX_REQUEST_BYTES} are read')
        return jsonify({'error': 'request too large', 'error_report': report}), 413

    @app.errorhandler(Exception)
    def unexpected(error):
        if isinstance(error, HTTPException):
            return jsonify({'error': error.name.lower()}), error.code
        text = f'The printer service failed: {exception_text(error)}'
        relay.log('connector_request_failed', path=routed_path(),
                  error=exception_text(error), trace=trace_text())
        return jsonify({'error': text, 'error_report': error_report(text)}), 500

    @app.route('/printer/connector/pair', methods=['POST'])
    def pair():
        # The address is counted first, so that an offer refused for its address counts
        # nothing toward the whole relay's sixty: one stranger offering without pause from
        # one address cannot use up every other address's offers. An offer the whole relay
        # refuses is given back to its address.
        own = f'address:{counted()}'
        refusal = limited('offer_address', own, settings.offers_per_address_per_minute)
        if refusal is None:
            refusal = limited('offer', 'relay', settings.offers_per_minute)
            if refusal is not None:
                relay.limiter.give_back('offer_address', own)
        if refusal is not None:
            line('pair', 429, code='rate_limited')
            return refusal
        try:
            # The connector's former token, when it has one (`pair --fresh` keeps it until
            # the new token is collected): its proof that the connector id it offers is its
            # own while a group's paired-printer record names it.
            token, connector, group, why = relay.offer(json_object(),
                                                    request.headers.get('User-Agent'),
                                                    bearer(), address(), listed=theirs())
        except StoreUnavailable as error:
            return unavailable('pair', error)
        if token is None:
            # The same body whatever was wrong, so that a guesser learns nothing.
            line('pair', 404, connector=connector, code=why)
            return jsonify({'error': 'not paired'}), 404
        line('pair', 200, connector=connector, group=group)
        relay.log('token_collected', connector=connector, group=group)
        return jsonify({'token': token})

    @app.route('/printer/connector/sync', methods=['POST'])
    def sync():
        connector, group, refusal = gate('sync', 'sync', settings.syncs_per_minute)
        if refusal is not None:
            return refusal
        body = dict(json_object())
        progress = body.pop('job_progress', None)
        progress = progress if isinstance(progress, dict) else None
        # The connector's request to be held: only `true` asks, so a connector as built, which
        # sends no such field, is answered at once as it expects.
        hold = body.pop('hold', None) is True
        # What the connector reports of a connection change: read apart from the snapshot,
        # which never keeps it.
        change_report = body.pop('connection_change', None)
        printer = (group, connector)
        relay.engine.note_connector(printer)
        boot, previous_boot = relay.sync_boot(printer, body)
        # The print the connector watches and the print stops it sent, before the snapshot:
        # a print that ended after the connector told the printer to stop it ends stopped.
        relay.print_stop_heard(printer, body)
        # The printer's answer to the stop message, at once: a refusal ends the print stop.
        relay.print_stop_answered(printer, body)
        reading = relay.read_report(printer, body)
        job = relay.engine.store_status(printer, body, progress, reading=reading)
        # The print going at the printer, the end of one seen there, the printer's word alone
        # and the printer notice (README-details.md, "The last print's ending"), before the
        # print stop's step can drop a stop sent for the print that ended.
        relay.printer_seen(printer, body, reading)
        # A print going from another source than the one its send named: one line.
        relay.source_used(printer, reading)
        relay.clear_silence(connector, group)
        # A printer that cannot be connected to: the record's fields and the outage's lines,
        # then the connection change the sync names (README-details.md).
        try:
            relay.outage_heard(printer, boot)
            relay.change_heard(printer, change_report, boot, previous_boot)
        except StoreUnavailable as error:
            return unavailable('sync', error, connector=connector, group=group)
        held_s = None
        if hold and relay.may_hold(printer, body, progress, job):
            job, held_s = held_wait(printer)
        try:
            # Each moment the sync brought (a collection, an end) is written before it is
            # answered; the connector repeats a 503, and a repeated sync hands out the same job.
            relay._settle(relay.live_of_connector(printer), strict=True)
        except StoreUnavailable as error:
            return unavailable('sync', error, connector=connector, group=group,
                               delivery=(job or {}).get('id'))
        kept = bounded_snapshot(body) or {}
        # The connector's stage, cut as a failure code is: whatever a connector sends, the line
        # stays short.
        stage = (progress or {}).get('stage')
        line('sync', 200, connector=connector, group=group, state=kept.get('state'),
             delivery=(job or {}).get('id'),
             stage=stage[:MAX_CODE_CHARS] if isinstance(stage, str) else None,
             held_s=held_s)
        # `holds` tells the connector that this relay holds an idle sync it asks to be held
        # (a relay that does not say so is never asked to hold one); `stopping`, that the
        # relay is stopping for a deploy, after which the connector waits a short random time.
        # `token`: a new token, signed with the current secret key, for a connector whose token
        # was signed with the previous one; the connector saves it and uses it from then on.
        answer = {'job': wire_job(job, 'filament_sources' in theirs()), 'holds': True,
                  'stopping': relay.stopping}
        # `printer_messages`: whether the connector is to send the printer's messages, said only
        # to a connector whose request lists the ability (left out means false).
        # With a yes, `printer_messages_filter`: which of them the connector leaves out as
        # unchanged, data from the relay's table (printer_reading.UNCHANGED_IGNORED).
        if 'printer_messages' in theirs():
            answer['printer_messages'] = settings.printer_messages
            if settings.printer_messages:
                answer['printer_messages_filter'] = printer_reading.message_filter()
        # `print_stop`: the group's print stop, given only to a connector that lists the
        # ability, at each sync until the print ends, it lapses or the printer did not stop.
        try:
            print_stop = relay.print_stop_for_sync(printer, 'print_stop' in theirs())
        except StoreUnavailable as error:
            return unavailable('sync', error, connector=connector, group=group)
        if print_stop is not None:
            answer['print_stop'] = print_stop
        # `removed` and `remove`, read and given only with the connector's `remove_files`: the
        # files it reports removed (or not on the printer) are marked, then the files of this
        # pairing's ended delivery jobs still to remove are named, at most 20, oldest first;
        # left out when there is none, as `print_stop` is.
        if 'remove_files' in theirs():
            try:
                relay.files_removed(printer, body.get('removed'))
                remove = relay.files_to_remove(printer)
            except StoreUnavailable as error:
                return unavailable('sync', error, connector=connector, group=group)
            if remove:
                answer['remove'] = remove
        # `connection_change`: the change held for this printer, given at every sync until a
        # sync names its id, only to a connector that lists the abilities of its values.
        try:
            change = relay.change_for_sync(printer, theirs())
        except StoreUnavailable as error:
            return unavailable('sync', error, connector=connector, group=group)
        if change is not None:
            answer['connection_change'] = change
        # `values_asked`: the asks for a printer's three values (printer_values), left out
        # when there is none.
        asked = relay.values_asked(printer)
        if asked:
            answer['values_asked'] = asked
        # `printers` (the connector's printers, each with its family's facts from
        # `relay.sync_printers`, which calls model_families.printer_family) is a shape to be
        # built: unit 2R adds it to this answer with the printers' ids.
        if g.get('new_token'):
            answer['token'] = g.new_token
        return jsonify(answer)

    def held_wait(printer):
        """The held wait: up to `held_wait_s` on the clock, ended at once by a delivery job
        published for this printer (`(group, connector)`), an unpairing of its group or the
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

    @app.route('/printer/connector/jobs/<job_id>/ack', methods=['POST'])
    def ack(job_id):
        connector, group, refusal = gate('ack', 'connector', settings.connector_requests_per_minute)
        if refusal is not None:
            return refusal
        printer = (group, connector)
        relay.engine.note_connector(printer)
        body = json_object()
        ok = bool(body.get('ok'))
        reason = reason_text(body.get('error'))
        code = body.get('code')[:MAX_CODE_CHARS] if isinstance(body.get('code'), str) \
            else None
        detail = reason_text(body.get('detail'), MAX_DETAIL_CHARS)
        # The printer's answer to the start, as the connector heard it: a refusal it names
        # (model_families.start_refusal) ends the delivery job with its own code.
        start_answer = body.get('start_answer')
        refused = relay.start_answered(start_answer if isinstance(start_answer, dict) else None)
        if refused is not None:
            ok, code = False, refused
            reason = reason or refused
        found, _number = relay.engine.finish_job(printer, job_id, ok=ok, reason=reason,
                                               error_code=code, detail=detail,
                                               fields=body.get('fields'))
        # A repeat of an acknowledgement answered 503: the engine took it the first time and
        # holds the job no more; its moment is written now.
        repeat = not found and relay.ack_unwritten(printer, job_id)
        # `printer_file`: the name the connector wrote on the printer, kept as given when it
        # is a plain name, written with the acknowledgement's moment; any other is dropped.
        printer_file = body.get('printer_file')
        if (found or repeat) and printer_file is not None:
            why = printer_file_refusal(printer_file)
            if why is None:
                relay.keep_printer_file(printer, job_id, printer_file)
            else:
                relay.log('printer_file_refused', connector=connector, group=group,
                          delivery=job_id, why=why)
        try:
            relay._settle([job_id] if found or repeat else (), strict=found or repeat)
        except StoreUnavailable as error:
            relay.note_ack_unwritten(job_id, written=False)
            return unavailable('ack', error, connector=connector, group=group, delivery=job_id[:16])
        if found or repeat:
            relay.note_ack_unwritten(job_id, written=True)
            found = True
        if not found:
            line('ack', 404, connector=connector, group=group, delivery=job_id[:16], ok=ok,
                 code_reported=code)
            return jsonify({'error': 'unknown job'}), 404
        line('ack', 200, connector=connector, group=group, delivery=job_id, ok=ok,
             code_reported=code)
        return jsonify({'ok': True})

    @app.route('/printer/connector/jobs/<job_id>/start', methods=['POST'])
    def start(job_id):
        """The start gate: the yes is written to the delivery job's record first."""
        connector, group, refusal = gate('start', 'connector', settings.connector_requests_per_minute)
        if refusal is not None:
            return refusal
        relay.engine.note_connector((group, connector))
        instance = json_object().get('instance')
        instance = instance if isinstance(instance, str) else ''
        try:
            outcome = relay.start_gate((group, connector), job_id, instance)
        except StoreUnavailable as error:
            return unavailable('start', error, connector=connector, group=group, delivery=job_id)
        status = {'unknown': 404, 'no_instance': 400}.get(outcome, 200)
        line('start', status, connector=connector, group=group, delivery=job_id[:16],
             outcome=outcome)
        if outcome == 'unknown':
            return jsonify({'error': 'unknown job'}), 404
        if outcome == 'no_instance':
            return jsonify({'error': 'the start gate needs the connector process to name '
                                     'itself',
                            'error_report': report_for_code(
                                'delivery.start_without_instance',
                                detail=f'instance {instance!r:.80}')}), 400
        return jsonify({'start': outcome == 'start', 'outcome': outcome})

    @app.route('/printer/connector/printer-values', methods=['POST'])
    def printer_values():
        """The connector's answer to an ask for a printer's three values
        (contracts/connector-relay.md, To be built): handed to printer_values.answer, `204`
        when an ask this relay holds took it, `404 {"error": "unknown ask"}` otherwise. Its
        body is never written to a line."""
        if (request.content_length or 0) > MAX_PRINTER_VALUES_BYTES:
            line('printer_values', 413, bytes=request.content_length,
                 code='delivery.request_too_large')
            report = report_for_code('delivery.request_too_large',
                                     detail=f'{request.content_length} bytes; at most '
                                            f'{MAX_PRINTER_VALUES_BYTES} are read')
            return jsonify({'error': 'request too large', 'error_report': report}), 413
        connector, group, refusal = gate('printer_values', 'connector',
                                         settings.connector_requests_per_minute)
        if refusal is not None:
            return refusal
        taken = relay.answer_printer_values((group, connector), json_object())
        line('printer_values', 204 if taken else 404, connector=connector, group=group)
        if not taken:
            return jsonify({'error': 'unknown ask'}), 404
        return Response(status=204)

    @app.route('/printer/connector/telemetry', methods=['POST'])
    def telemetry():
        """Connector telemetry (telemetry.py): a token is optional, and when there is one it
        must verify, name the body's connector and be the paired connector's. The token is
        read first: it decides how much of the body is read (telemetry.py's two limits); a
        body stated over the limit is refused unread, and one of no stated length is read to
        one byte past it at most."""
        token = bearer()
        identity = relay.read_token_and_key(token) if token else None
        limit = tm.MAX_PROVEN_BODY_BYTES if identity is not None else tm.MAX_BODY_BYTES
        stated = request.content_length
        if stated is not None and stated > limit:
            line('telemetry', 400, code='too_large', bytes=stated)
            return jsonify({'error': 'request too large'}), 400
        request.max_content_length = limit + 1
        data = request.stream.read(limit + 1)
        if len(data) > limit:
            line('telemetry', 400, code='too_large', bytes=len(data))
            return jsonify({'error': 'request too large'}), 400
        try:
            parsed = json.loads(data) if request.is_json else None
        except (ValueError, RecursionError):
            parsed = None                   # not JSON, or nested deeper than the parser goes
        try:
            connector, boot, head, reports, printer_messages = tm.parse(parsed)
        except tm.BadRequest as error:
            line('telemetry', 400, code='bad_request', error=str(error))
            return jsonify({'error': str(error)}), 400
        head = {**code(), **head}
        named = identity is not None and identity[0] == connector
        group = identity[1] if named else None
        retry = relay.telemetry.limited(named, connector, counted(), group=group)
        if retry is not None:
            line('telemetry', 429, connector=connector if named else None, group=group,
                 code='rate_limited')
            response = jsonify({'error': 'rate limited'})
            response.status_code = 429
            response.headers['Retry-After'] = str(retry)
            return response
        if token and not named:
            line('telemetry', 401, code='token_invalid')
            return jsonify({'error': 'repair'}), 401
        if named:
            try:
                paired = relay.paired_connector(connector, group, identity[3])
            except StoreUnavailable as error:
                return unavailable('telemetry', error, connector=connector, group=group)
            if not paired:
                line('telemetry', 403, connector=connector, group=group, code='unpaired')
                return jsonify({'error': 'unpaired'}), 403
            relay.heard((group, connector), request.headers.get('User-Agent'), theirs())
        through, printed = relay.telemetry.take(
            connector=connector, boot=boot, head=head, reports=reports, group=group,
            address=address(), printer_messages=printer_messages)
        line('telemetry', 200, connector=connector, group=group, verified=named,
             reports=len(reports), accepted_through=through,
             printer_messages=None if printer_messages is None else len(printer_messages),
             printer_messages_through=printed)
        answer = {'accepted_through': through}
        if printed is not None:
            answer['printer_messages_through'] = printed
        return jsonify(answer)

    @app.route('/printer/connector/ping')
    def ping():
        connector, group, refusal = gate('ping', 'connector', settings.connector_requests_per_minute)
        if refusal is not None:
            return refusal
        line('ping', 200, connector=connector, group=group)
        return jsonify(relay.engine.ping((group, connector)))

    @app.route('/printer/download/<delivery_id>/<download>')
    def fetch(delivery_id, download):
        refusal = limited('download', f'address:{counted()}',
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
            line('download', 404, connector=delivery.connector, group=delivery.group,
                 delivery=delivery.id, slice=record['slice'], code='sliced_file_gone')
            return jsonify({'error': 'File not found or expired'}), 404
        except StoreUnavailable as error:
            return unavailable('download', error, delivery=delivery.id)
        line('download', 200, connector=delivery.connector, group=delivery.group,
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
