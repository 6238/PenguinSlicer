"""The routes kept for pages of before, and the line each request to one writes (the plan
before other Onshape groups, unit 1P and its decision 21; the editing design's details,
"Retiring the read for pages of before").

A shape kept for pages loaded before a deploy is retired in the first release after the log
shows no request for it in 7 days. So every request to a kept route, whatever its answer,
writes one line `kept_route_request`: `route` (the name in `KEPT`), `status`, and when known
`user_key`, `group` and `page_version` (the page's `X-PenguinSlicer-Page`, when of a version's
form). The log reader's report `kept-routes` counts them (`log_reading.report_kept_routes`),
the test identity's left out, since the walk after each deploy asks the kept shapes too.

A kept route is a method and a route's template, and the query parameter and value that ask
for the new shape instead: a request without that value is one of a page of before.
`GET /api/printer`, kept from stage 2 of that plan, is in `KEPT` with `parameter` None: a
page of several printers reads `GET /api/printers`, so its every request is one of a page of
before.
"""

from dataclasses import dataclass

from flask import g, request

from .context import context
from .version import is_version

PAGE_HEADER = "X-PenguinSlicer-Page"


@dataclass(frozen=True)
class Kept:
    """A route kept for pages of before: `name`, as the line writes it; the request's `method`
    and `path` (the route's template); the query `parameter` and its `value` that ask for the
    new shape (None: every request is a page of before's); `label`, as the report says it."""

    name: str
    method: str
    path: str
    parameter: str | None
    value: str | None
    label: str


KEPT = (
    Kept("configuration_format_1", "GET", "/api/configuration", "shape", "new",
         "GET /api/configuration without shape=new"),
    Kept("settings_table_format_1", "GET", "/api/settings-table", "format", "2",
         "GET /api/settings-table without format=2"),
    # Stage 2: a page of several printers reads `GET /api/printers`.
    Kept("printer_status", "GET", "/api/printer", None, None, "GET /api/printer"),
)


def register(app):
    app.after_request(_noted)


def kept_route():
    """The kept route this request is one of a page of before's, or None."""
    rule = request.url_rule
    if rule is None:
        return None
    for kept in KEPT:
        if request.method == kept.method and rule.rule == kept.path and (
                kept.parameter is None or request.args.get(kept.parameter) != kept.value):
            return kept
    return None


def _noted(response):
    kept = kept_route()
    if kept is None:
        return response
    fields = {}
    who = g.get("penguin_identity")
    if who is not None:
        fields["user_key"] = who.user_id
    if g.get("penguin_group") is not None:
        fields["group"] = g.penguin_group
    page = request.headers.get(PAGE_HEADER, "")
    if is_version(page):
        fields["page_version"] = page
    context()["log"].write("kept_route_request", route=kept.name,
                           status=response.status_code, **fields)
    return response
