"""The front server's application, and the rules every request meets
(README-details.md, "Rules for every request" and "The version, and old and new versions
together").

- It offers exactly the requests of the contract's table that are built, and answers any
  other path or method `404` `front.no_such_request`: an `OPTIONS` request too, and a path
  differing only by a doubled or trailing slash. A `HEAD` is answered wherever a `GET` is,
  but for a camera picture, which a `GET` alone fetches.
- Every failure is an error report as the whole JSON body. A handler refuses by raising
  `FrontError`, or passes another component's report unchanged by raising `PassedReport`. A
  request body that should be JSON and is not is `400` `front.bad_request` (`json_body`). An
  exception inside is `500` `front.unexpected`; its trace goes to the log under an incident
  id that the report's `detail` names.
- Every error report answered writes one log line (`error`): its code, status, method and
  path, the user key and the current group when known, and the page's version when the
  request carries one of the version's form.
- Every answer, whatever its status, carries `X-PenguinSlicer-Version`, and every answer
  except a page file (marked by `page_file`) carries `Cache-Control: no-store`. An answer to
  a signed-in request whose cookie is due carries the cookie moving its thirty days on.
"""

import json
import secrets
import traceback

from flask import Flask, Response, g, request
from werkzeug.exceptions import HTTPException, MethodNotAllowed, NotFound

from . import (asking, catalog_routes, claude_files, claude_signin, claude_sweep, configuration, connector_versions,
               connector_routes, docs, failure_check, from_wizard, groups_again, guides, history_routes, hosting,
               identity, joints, landing, pages, panel, panel_lines, parts, picks, printer, reports,
               requests_timing, sentry, settings_table, signing_in, slices, streams)
from .log import Log
from .onshape import Onshape
from .panel_rules import request_page_id
from .token_renewal import Renewals
from .streams import Streams
from .sweep import Sweeper
from .answers import json_body, page_file, target_path as _path  # noqa: F401 - used by tests
from .buckets import FolderBucket
from .claude_engine import MAIN as ENGINE_MAIN
from .claude_engine import Engine
from .claude_files import ClaudeFiles
from .claude_following import Followings
from .claude_plates import ClaudePlates
from .collecting import Collector
from .context import EXTENSION
from .cookie import CookieKey
from .errors import FrontError, PassedReport, error_report, frames_of
from .following import Follower
from .gathering import Gatherer
from .keeping import Keeping
from .newest import Newest
from .ratelimit import RateLimit
from .relaying import make_relay
from .slice_client import SliceClient
from .settings import REDUCED_WORDS
from .version import is_version, version_at

VERSION_HEADER = "X-PenguinSlicer-Version"
PAGE_HEADER = "X-PenguinSlicer-Page"
#: The bytes of a cookie key made at start, when none is given (the development identity on).
MADE_KEY_BYTES = 32


def create_app(settings, *, clock, log, version=None, state_bucket=None, slice_client=None,
               relay_package=None, sentry_sender=None, claude_engine=None):
    """The front server's application. `log` takes `write(event, **fields)`; `version` is
    the release's, or else the settings', or else the one made from this moment;
    `state_bucket` is the state bucket, or else the folder of the settings; `slice_client`
    the client for the slice service, or else one for the settings' address;
    `relay_package` printer delivery's relay package (from phase 5), of which one relay is
    made here (`relaying.make_relay`), or else none, and then no path under `/printer/` is
    served, nor the printer connector's download addresses (`connector_versions`), whose
    folder is read here with a relay; a folder holding half a connector version raises a
    `SettingError`, which stops the start.

    The wizard's page files are read here, once; a folder that cannot be served raises
    `pages.PagesUnusable`, which stops the start. With no cookie key given (allowed only with
    the development identity on), a key is made here and kept in memory only (the start says
    so in its `cookie_key_made` line): a restart then makes every cookie unreadable, and the
    page's trip signs the development identity in again at once.

    `sentry_sender` is the sender to Sentry (`sentry.Sender`) whose record of faults sent the
    running server read before making the application; else one is made here, its record
    unread. A real log (`log.Log`) routes every line to it.

    `claude_engine` is the plate engine for Claude's tools, or else the one of the settings,
    started by the running server; made, with all that is Claude's, only when the settings let
    somebody in."""
    app = Flask("penguin_front", static_folder=None)
    version = version or settings.version or version_at(clock.now())
    state_bucket = state_bucket or hosting.state_bucket(settings, clock)
    sender = sentry_sender or sentry.Sender(settings, clock, bucket=state_bucket,
                                            version=version)
    if isinstance(log, Log):
        log.sentry = sender
    if settings.cookie_key is not None:
        cookie_key = CookieKey(settings.cookie_key, settings.cookie_key_previous)
    else:
        cookie_key = CookieKey(secrets.token_bytes(MADE_KEY_BYTES))
    app.extensions[EXTENSION] = {
        "settings": settings, "clock": clock, "log": log, "version": version,
        # This process's start, for the report of its joints (joints.py).
        "started_at": clock.now(),
        "cookie_key": cookie_key,
        "pages": pages.load_pages(settings.wizard_dist, version,
                                  printer_poll_s=settings.printer_poll_s,
                                  retry_first_wait_s=settings.retry_first_wait_s,
                                  loop_guard_times=settings.loop_guard_times,
                                  require_open=settings.hosted),
        "state_bucket": state_bucket,
        "sentry": sender,
        "slice": slice_client or SliceClient(settings.slice_url),
        "part_uploads": RateLimit(clock, parts.PART_UPLOADS_PER_MINUTE),
        "part_uploads_per_minute": parts.PART_UPLOADS_PER_MINUTE,
        "submissions": RateLimit(clock, slices.SUBMISSIONS_PER_MINUTE),
        "submissions_per_minute": slices.SUBMISSIONS_PER_MINUTE,
        # Failed sign-ins, from phase 3: by the client's address and for the whole service.
        "sign_in_failures": RateLimit(clock, signing_in.SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE),
        "sign_in_failures_all": RateLimit(clock, signing_in.SIGN_IN_FAILURES_PER_MINUTE),
        # The client for Onshape, from phase 3; None with the development identity on, which
        # signs in without Onshape.
        "onshape": onshape_client(settings, clock=clock, log=log),
        # What this front server remembers of its renewals of users' tokens, from phase 4.
        "renewals": Renewals(clock),
    }
    ctx = app.extensions[EXTENSION]
    if isinstance(log, Log):
        # Each request to the slice service says whether its group's record is kept in full.
        ctx["slice"].in_full = log.record.in_full
        ctx["slice"].in_full_here = log.record.in_full_here
    # The connector versions, read once, here, before the relay is made: a folder holding
    # half of the one offered stops the start (a `SettingError`). The documentation site's
    # folder is read once per process, by `docs.register` (`docs.load`).
    ctx["connector_versions"] = None if relay_package is None else \
        connector_versions.read(settings, bucket=state_bucket, log=log)
    # The relay, made here and started by the running server before it serves.
    ctx["relay"], ctx["relay_key_made"] = (None, False) if relay_package is None else \
        make_relay(relay_package, settings=settings, bucket=ctx["state_bucket"], clock=clock,
                   log=log, versions=ctx["connector_versions"])
    ctx["relay_package"] = relay_package
    # The reduced form is never silent: once nothing more can refuse the start, one warning
    # line for each thing this front server runs without (settings.reductions), printed and
    # in the log, at every start.
    for what in settings.reductions:
        log.write("reduced_form", what=what, detail=REDUCED_WORDS[what])
    # The relay's word on a sliced file's prints, wherever the front server reckons expiry.
    ctx["keeping"] = Keeping(ctx["relay"], relay_package, log)
    # Whether this front server is the newest of those alive on the buckets, asked before each
    # round of background work; armed by the running server at its start and claimed once
    # Railway gives it traffic (`server.serve`), and until then nothing is read. Its own
    # rounds, which refresh its record or watch another's, run at the gathering's interval.
    ctx["newest"] = newest = Newest(bucket=ctx["state_bucket"], clock=clock, log=log,
                                    version=version, every_s=settings.log_gather_s)
    ctx["follower"] = Follower(clock=clock, slice_client=ctx["slice"],
                               bucket=ctx["state_bucket"], log=log, keeping=ctx["keeping"],
                               newest=newest)
    ctx["streams"] = Streams(clock)
    # The seams of the Sentry work (docs/plans/2026-12-16-sentry-plan.md, "Shared files and
    # their seams"). `loops`: more `Every` loops of background work, which a module adds from
    # its `register` and the running server starts with the rest of the background work and
    # waits for at the stop (`server._start_background`, `server._end`). `at_drain_end`:
    # callables the running server calls, each once, after the drain and before the log
    # stops. `sentry_counts`: a callable giving the counts the sweep's line carries.
    ctx["loops"] = []
    ctx["at_drain_end"] = []
    # The sender's counts since the last sweep, on the sweep's line; and what it reads at
    # each event: whether this front server is at work (its record's writer), the relay's
    # values in hand, and the printer connector's own names.
    ctx["sentry_counts"] = sender.counts
    sender.newest, sender.relay, sender.connector = newest, ctx["relay"], \
        ctx["connector_versions"]
    # Started by the running server (`server.serve`), not here: an application built for a
    # test sweeps only when the test asks.
    ctx["sweeper"] = Sweeper(clock=clock, bucket=ctx["state_bucket"],
                             follower=ctx["follower"], log=log,
                             log_bucket=getattr(log, "bucket", None), keeping=ctx["keeping"],
                             keep_log_within=isinstance(getattr(log, "bucket", None),
                                                        FolderBucket), newest=newest,
                             counts=lambda: ctx["sentry_counts"]())
    # Started by the running server too: what the slice service holds, found again at start.
    ctx["collector"] = Collector(clock=clock, slice_client=ctx["slice"],
                                 bucket=ctx["state_bucket"], follower=ctx["follower"], log=log,
                                 newest=newest)
    # And the gathering of the slice service's log lines, every 5 seconds (LOG_GATHER_S, or
    # PENGUIN_LOG_GATHER_S).
    ctx["gatherer"] = Gatherer(clock=clock, slice_client=ctx["slice"],
                               bucket=ctx["state_bucket"], follower=ctx["follower"], log=log,
                               every_s=settings.log_gather_s, newest=newest)
    # A front server that finds a newer one stops its background work at once and goes on
    # answering requests: each following, collecting, gathering and sweep asks `may_work`
    # first and is refused, and the relay does no more of its own rounds' writing. Standing
    # down is undone when the newer one's record goes stale (`Newest.round`): the relay is
    # told, and the running server starts the background work again (`server._begin`).
    if ctx["relay"] is not None:
        newest.on_stand_down(ctx["relay"].stand_down)
        newest.on_take_up(ctx["relay"].take_up)
    # PenguinSlicer through Claude (claude_mcp.py): None where nobody can be let in.
    ctx["claude_mcp"] = None
    if settings.claude_offered:
        # Imported only here: the protocol's package takes longer to read than all the rest.
        from .claude_mcp import ClaudeMcp

        kept = {"bucket": ctx["state_bucket"], "clock": clock, "log": log}
        ctx["claude_engine"] = claude_engine or Engine([settings.engine, ENGINE_MAIN],
                                                       clock=clock, log=log)
        ctx["claude_plates"] = ClaudePlates(**kept)
        ctx["claude_files"] = ClaudeFiles(**kept, base_url=settings.base_url)
        ctx["claude_followings"] = Followings(**kept)
        ctx["claude_sweep"] = claude_sweep.register(ctx)
        ctx["claude_mcp"] = ClaudeMcp(app, ctx)
        claude_files.register(app)
    # Every routes module, each adding its own routes in its `register`: a new route is added
    # inside its module, never here (`catalog_routes` and `history_routes` are filled so).
    for part in (pages, identity, signing_in, configuration, history_routes, settings_table,
                 catalog_routes, parts, slices, asking, streams, reports, printer, hosting,
                 joints, docs, landing, guides, panel, picks, panel_lines, groups_again, requests_timing,
                 failure_check, claude_signin):
        part.register(app)
    if relay_package is not None:
        connector_versions.register(app)
    if isinstance(log, Log):
        log.record.know_paths(app.url_map.iter_rules())
    # The connector's requests, every path under /printer/, go to the relay before any rule of
    # a page's request is applied.
    app.wsgi_app = connector_routes.routing(app.wsgi_app, ctx)
    # So do Claude's, at /mcp, to the protocol's own server.
    if ctx["claude_mcp"] is not None:
        app.wsgi_app = ctx["claude_mcp"].routing(app.wsgi_app)

    @app.before_request
    def not_offered():
        # A doubled slash anywhere is refused here, before the handler runs, on the path of
        # the request's target as sent: waitress drops a path's leading slashes before the
        # application sees it (so `//x` would be served as `/x`), a target without a leading
        # slash would be served as if it had one, and the web framework answers a doubled
        # slash elsewhere with a redirect. An encoded slash (`%2F`) is refused anywhere: the
        # server decodes it into a slash, so `/t%2Fx` would be served as `/t/x`, and no path
        # of the contract's table holds one.
        sent = _path()
        if request.method == "OPTIONS" or not sent.startswith("/") or "//" in sent \
                or "%2f" in sent.lower() or "//" in request.environ.get("PATH_INFO", ""):
            raise FrontError("front.no_such_request",
                             f"{request.method} {_shown()} is not offered")

    # After the check of what is offered, so that a request not offered is answered `404`.
    from_wizard.register(app)

    @app.errorhandler(FrontError)
    def refused(error):
        response = _answer_report(log, error.status, error.report)
        response.headers.update(error.headers)
        return response

    @app.errorhandler(PassedReport)
    def passed(error):
        response = _answer_report(log, error.status, error.report, body=error.body)
        response.headers.update(error.headers)
        return response

    @app.errorhandler(Exception)
    def failed(exc):
        if isinstance(exc, (NotFound, MethodNotAllowed)):
            return _answer_report(log, 404, error_report(
                "front.no_such_request", f"{request.method} {_shown()} is not offered"))
        if isinstance(exc, HTTPException) and exc.code < 500:
            return _answer_report(log, 400, error_report(
                "front.bad_request", f"{exc.code} {exc.name}: {exc.description}"))
        incident = secrets.token_hex(6)
        trace = "".join(traceback.format_exception(exc))
        return _answer_report(log, 500, error_report(
            "front.unexpected", f"unexpected failure, incident {incident}; its trace is in "
                                "the server log"), incident=incident, trace=trace,
            **frames_of(exc))

    @app.after_request
    def every_answer(response):
        identity.extend_cookie(response)
        response.headers[VERSION_HEADER] = app.extensions[EXTENSION]["version"]
        if not getattr(response, "penguin_page_file", False):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


def onshape_client(settings, *, clock, log):
    """The client for Onshape of `settings`, its callback at `<PENGUIN_BASE_URL>/signin/
    callback`, the address registered with the Onshape app; None with the development identity
    on. With PENGUIN_ONSHAPE_RECORD given (the calibration command), it tells the record the
    shape of every answer."""
    if settings.dev_identity or "sign_in" in settings.reductions:
        return None                  # no trip is made: the development identity, or none set up
    recorder = None
    if settings.onshape_record is not None:
        from .calibration import recording_for
        recorder = recording_for(settings.onshape_record)
    return Onshape(client_id=settings.onshape_client_id,
                   client_secret=settings.onshape_client_secret,
                   redirect_uri=settings.base_url + "/signin/callback", log=log, clock=clock,
                   authorize_url=settings.onshape_authorize_url,
                   token_url=settings.onshape_token_url, api_url=settings.onshape_api_url,
                   recorder=recorder)


def _shown():
    """The path of the request in hand as a line or a report may hold it: of an address whose path
    is a secret, the route alone."""
    return connector_routes.logged_path(request.environ)


def _answer_report(log, status, report, body=None, **extra):
    """Answer `report` (as `body` when another component's bytes are passed unchanged),
    writing its `error` line, with the user key and the current group when known."""
    line = {"code": report["code"], "status": status, "method": request.method,
            "path": _shown()}
    page_id = request_page_id(request.headers)
    if page_id is not None:
        line["page_id"] = page_id
    who = g.get("penguin_identity")
    if who is not None:
        line["user_key"] = who.user_id
    if g.get("penguin_group") is not None:
        line["group"] = g.penguin_group
    page = request.headers.get(PAGE_HEADER, "")
    if is_version(page):
        line["page_version"] = page
    if status != 500:
        line["detail"] = report.get("detail")
    log.write("error", **line, **extra)
    return Response(body if body is not None else json.dumps(report), status,
                    mimetype="application/json")
