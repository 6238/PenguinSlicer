"""The plain pages the front server serves where the wizard's code cannot run: the failed
sign-in page, the signed-out page and, from phase 4, the small window's last page (README-details.md,
"Signing in", "Signing out" and "Serving the wizard's pages";
contracts/wizard-front-server.md; contracts/onshape-front-server.md).

Each is a small HTML page with the header's first line ("PenguinSlicer"), its sentences and
at most one button, a link. It holds none of the wizard's code and no style of its own. The
first two hold no script, but for a sign-in Onshape asked to wait with, whose page runs
`/open/again-at.js` to write the time from which it works again; the small window's last page runs one, the Onshape integration's
`/open/window-end.js`, a file of its own address, so the content security policy every page
answer carries (`pages.policy`) allows each as it is. The Connect page, which also runs one
of the Onshape integration's scripts, is panel.py's. Every text from elsewhere is escaped.
"""

import math
from html import escape
from urllib.parse import quote

from flask import Response

from .context import context

#: The header's first line, as the wizard's header holds it.
HEADER = "PenguinSlicer"
SIGN_IN = "Sign in with Onshape"
#: The failed sign-in page's first sentence and its last, as the wizard's guide gives them
#: ("Signing in"); the error report's `message` and `remedy` come between.
COULD_NOT_SIGN_IN = "PenguinSlicer could not sign you in with Onshape."
KEPT = "Your parts, layout and settings are kept in this browser."
SIGNED_OUT = "You are signed out of PenguinSlicer."


def signin_link(return_to=None):
    """The address of a new trip, coming back to `return_to` (a path of this site)."""
    if return_to in (None, "", "/", "/app"):
        return "/signin"
    return "/signin?return=" + quote(return_to, safe="")


#: The small script that writes a wait's end in the user's own time zone, on the two pages of a
#: failed sign-in (`again_in`).
AGAIN_AT = '<script type="module" src="/open/again-at.js"></script>'


def again_in(wait_s):
    """The remedy of a sign-in Onshape asked to wait with, for a browser that runs no script:
    the page's script writes the time in its place."""
    if wait_s < 60:
        return f"Sign in again in {wait_s} s."
    minutes = math.ceil(wait_s / 60)
    if minutes < 120:
        return f"Sign in again in {minutes} {'minute' if minutes == 1 else 'minutes'}."
    return f"Sign in again in {math.ceil(minutes / 60)} hours."


def _failed_sentences(report, wait_s):
    """The four sentences of a failed sign-in, the third marked with the wait's seconds."""
    marked = "" if wait_s is None else f' id="again-at" data-wait-s="{wait_s}"'
    return "".join([f"<p>{escape(COULD_NOT_SIGN_IN)}</p>", f"<p>{escape(report['message'])}</p>",
                    f"<p{marked}>{escape(report['remedy'])}</p>", f"<p>{escape(KEPT)}</p>"])


def _page(title, body, button=None, status=200, script=""):
    if button is not None:
        label, href = button
        body += f'<p><a href="{escape(href)}">{escape(label)}</a></p>'
    html = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{escape(title)}</title></head><body><header><h1>{escape(HEADER)}</h1>"
            f"</header><main>{body}</main>{script}</body></html>\n")
    response = Response(html, status, mimetype="text/html")
    from .pages import policy  # pages imports identity, which this module must not need
    response.headers["Content-Security-Policy"] = policy(context()["settings"])
    return response


def failed_sign_in(report, status, return_to, wait_s=None):
    """The failed sign-in page: the report's sentences between the guide's two, and Sign in
    with Onshape, a new trip back to the same `return`."""
    return _page(HEADER, _failed_sentences(report, wait_s), (SIGN_IN, signin_link(return_to)),
                 status, "" if wait_s is None else AGAIN_AT)


#: The small window's last page, signed in (contracts/onshape-front-server.md, "The small
#: window's last page").
WINDOW_SIGNED_IN = "You are signed in to PenguinSlicer. This window closes by itself."
#: The same page when the panel's browser keeps the sign-in out of the panel (`press=1`): such a
#: browser lets the panel ask for it only after the user pressed something on a page of
#: PenguinSlicer's own, so the window closes at a press.
WINDOW_PRESS = "You are signed in to PenguinSlicer. Press Continue to go back to Onshape."
CONTINUE = '<p><button id="window-end-continue" type="button">Continue</button></p>'


def window_end(report, status=200, press=False, wait_s=None):
    """The small window's last page (phase 4), in place of every ending of a trip made with
    `window=1`: signed in when `report` is None (with the button
    Continue when `press`), else failed, with the failed sign-in page's
    four sentences and the report as JSON in `window-end-report`, every `<` written
    `\\u003c` so that no text of it ends the element. Its one script is the Onshape
    integration's, served at `/open/window-end.js`."""
    import json

    if report is None:
        outcome, data = "signed_in", ""
        body = f"<p>{escape(WINDOW_PRESS if press else WINDOW_SIGNED_IN)}</p>"
    else:
        outcome = "sign_in_failed"
        body = _failed_sentences(report, wait_s)
        data = ('<script type="application/json" id="window-end-report">'
                + json.dumps(report).replace("<", "\\u003c") + "</script>\n")
    if report is None and press:
        body += CONTINUE
    html = ("<!doctype html>\n"
            '<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>\n'
            '<link rel="stylesheet" href="/open/open.css"></head>\n'
            f'<body data-penguinslicer-page="window-end" data-outcome="{outcome}">\n'
            f"<header><h1>{escape(HEADER)}</h1></header>\n"
            f"<main>{body}</main>\n"
            f"{data}"
            '<script type="module" src="/open/window-end.js"></script>\n'
            "</body></html>\n")
    response = Response(html, status, mimetype="text/html")
    from .pages import policy
    response.headers["Content-Security-Policy"] = policy(context()["settings"])
    return response


def signed_out():
    """`GET /signed-out`: nothing on it leaves for Onshape by itself."""
    return _page(HEADER, f"<p>{escape(SIGNED_OUT)}</p>", (SIGN_IN, signin_link()))
