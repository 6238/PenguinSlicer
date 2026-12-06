"""The plain pages the front server serves where the wizard's code cannot run: the failed
sign-in page, the signed-out page, the page for Safari and, from phase 4, the small window's
last page (README-details.md, "Signing in", "Signing out" and "Serving the wizard's pages";
contracts/wizard-front-server.md; contracts/onshape-front-server.md).

Each is a small HTML page with the header's first line ("PenguinSlicer"), its sentences and
at most one button, a link. It holds none of the wizard's code and no style of its own. The
first three hold no script; the small window's last page runs one, the Onshape integration's
`/open/window-end.js`, a file of its own address, so the content security policy every page
answer carries (`pages.policy`) allows each as it is. The Connect page, which also runs one
of the Onshape integration's scripts, is panel.py's. Every text from elsewhere is escaped.
"""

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
NEEDS_CHROME = "PenguinSlicer needs Chrome."
NEEDS_CHROME_MORE = ("It does not work in Safari. Open this address in Chrome; Edge works "
                     "too.")


def signin_link(return_to=None):
    """The address of a new trip, coming back to `return_to` (a path of this site)."""
    if return_to in (None, "", "/"):
        return "/signin"
    return "/signin?return=" + quote(return_to, safe="")


def _page(title, sentences, button=None, status=200):
    body = "".join(f"<p>{escape(text)}</p>" for text in sentences)
    if button is not None:
        label, href = button
        body += f'<p><a href="{escape(href)}">{escape(label)}</a></p>'
    html = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{escape(title)}</title></head><body><header><h1>{escape(HEADER)}</h1>"
            f"</header><main>{body}</main></body></html>\n")
    response = Response(html, status, mimetype="text/html")
    from .pages import policy  # pages imports identity, which this module must not need
    response.headers["Content-Security-Policy"] = policy(context()["settings"])
    return response


def failed_sign_in(report, status, return_to):
    """The failed sign-in page: the report's sentences between the guide's two, and Sign in
    with Onshape, a new trip back to the same `return`."""
    return _page(HEADER, [COULD_NOT_SIGN_IN, report["message"], report["remedy"], KEPT],
                 (SIGN_IN, signin_link(return_to)), status)


#: The small window's last page, signed in (contracts/onshape-front-server.md, "The small
#: window's last page").
WINDOW_SIGNED_IN = "You are signed in to PenguinSlicer. This window closes by itself."


def window_end(report, status=200):
    """The small window's last page (phase 4), in place of every ending of a trip made with
    `window=1`: signed in when `report` is None, else failed, with the failed sign-in page's
    four sentences and the report as JSON in `window-end-report`, every `<` written
    `\\u003c` so that no text of it ends the element. Its one script is the Onshape
    integration's, served at `/open/window-end.js`."""
    import json

    if report is None:
        outcome, sentences, data = "signed_in", [WINDOW_SIGNED_IN], ""
    else:
        outcome = "sign_in_failed"
        sentences = [COULD_NOT_SIGN_IN, report["message"], report["remedy"], KEPT]
        data = ('<script type="application/json" id="window-end-report">'
                + json.dumps(report).replace("<", "\\u003c") + "</script>\n")
    body = "".join(f"<p>{escape(text)}</p>" for text in sentences)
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
    return _page(HEADER, [SIGNED_OUT], (SIGN_IN, signin_link()))


def needs_chrome():
    """The page for Safari, signed in or not, in a tab or in Onshape's panel."""
    return _page(HEADER, [NEEDS_CHROME, NEEDS_CHROME_MORE])


def is_safari(user_agent):
    """Whether `user_agent` is Safari's: it names `Safari` and none of `Chrome`, `Chromium`,
    `CriOS` or `Edg`, which every Chromium browser's names beside it (README-details.md,
    "Serving the wizard's pages")."""
    text = user_agent or ""
    return "Safari" in text and not any(name in text for name in
                                        ("Chrome", "Chromium", "CriOS", "Edg"))
