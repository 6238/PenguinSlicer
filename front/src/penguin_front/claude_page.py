"""Claude's connecting page (docs/specs/2027-01-01-claude-prints-design.md, "Connecting";
its details, "Sign-in, exactly"): who asks and where the answer goes, one field for the
connection code, and what was wrong with one typed before.

It holds no script, loads nothing and no other site may show it in a frame. Its one style is
in the page and is let through by its SHA-256. Its colours and sizes are the wizard's
(wizard/src/css/type.css, panel.css). Every text from elsewhere is escaped.
"""

import base64
import hashlib
from html import escape

from flask import Response

TITLE = "Connect Claude to PenguinSlicer"

_STYLE = """
body { margin: 0; background: #f6f8fa; color: #1f2328;
  font: 14px/20px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
main { max-width: 420px; margin: 24px auto; padding: 24px 16px; box-sizing: border-box;
  background: #ffffff; border: 1px solid #d0d7de; border-radius: 8px; }
h1 { margin: 0 0 12px; font-size: 18px; line-height: 24px; font-weight: 600; }
p { margin: 0 0 12px; overflow-wrap: anywhere; }
a { color: #2f81f7; }
label { display: block; margin: 0 0 4px; font-size: 12px; line-height: 16px; color: #5a6570; }
input { width: 100%; box-sizing: border-box; margin: 0 0 12px; padding: 6px 8px;
  border: 1px solid #d0d7de; border-radius: 6px; text-transform: uppercase;
  font: 16px/24px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
button { padding: 6px 16px; border: 0; border-radius: 6px; background: #2f81f7; color: #ffffff;
  font: inherit; font-weight: 600; cursor: pointer; }
[role=alert] { color: #d1242f; }
"""
_STYLE_HASH = base64.b64encode(hashlib.sha256(_STYLE.encode()).digest()).decode()
#: No `form-action`: a browser holds the answer's redirect, which goes to the client's own
#: address, to it too. The form itself names no address, so it goes to this page's.
POLICY = (f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; base-uri 'none'; "
          "frame-ancestors 'none'")

#: Why a typed code connected nothing (`claude_codes.NotTaken`), in the page's words.
NOT_TAKEN = {
    "wrong": "This is not the connection code PenguinSlicer shows. Compare the two and type it "
             "again.",
    "no_longer_good": "This connection code is no longer good. Press Show a connection code in "
                      "PenguinSlicer again and type the new one.",
    "too_many": "Too many wrong connection codes were typed. Wait a minute, then type it again.",
}
#: Why there is nothing to type a code for.
UNKNOWN_CLIENT = ("PenguinSlicer does not know the program that opened this page.",
                  "Only Claude and Claude Code can be connected. Start again from one of them.")
FROM_ELSEWHERE = ("The connection code did not come from PenguinSlicer's own page.",
                  "Close this page and press Connect in Claude again.")
NOT_NOW = ("PenguinSlicer could not connect Claude just now.",
           "Press Show a connection code in PenguinSlicer again in a moment, then press "
           "Connect in Claude.")


def _page(body, status):
    html = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{TITLE}</title><style>{_STYLE}</style></head>"
            f"<body><main><h1>{TITLE}</h1>{body}</main></body></html>\n")
    response = Response(html, status, mimetype="text/html")
    response.headers["Content-Security-Policy"] = POLICY
    return response


def form(client_name, client_host, answer_host, on_this_computer, not_taken=None):
    """The page with its field. `client_host` and `answer_host` are the hosts of the client's
    address and of the one the answer goes to; `not_taken` why the code typed before connected
    nothing."""
    where = (f"<p>The answer goes to a program on this computer ({escape(answer_host)}). "
             "Go on only if you started this from Claude Code.</p>") if on_this_computer else \
        f"<p>The answer goes to {escape(answer_host)}.</p>"
    wrong = "" if not_taken is None else \
        f'<p role="alert" id="not-taken">{escape(NOT_TAKEN[not_taken])}</p>'
    return _page(
        f"<p>{escape(client_name)} ({escape(client_host)}) asks to use PenguinSlicer for you."
        f"</p>{where}"
        '<p><a href="/app" target="_blank" rel="noopener">Open PenguinSlicer</a>, go to Claude '
        "in its configuration and press Show a connection code.</p>"
        f'{wrong}<form method="post"><label for="code">Connection code</label>'
        '<input id="code" name="code" required autofocus autocomplete="off" '
        'autocapitalize="characters" spellcheck="false" maxlength="20"'
        f'{"" if not_taken is None else " aria-invalid=true aria-describedby=not-taken"}>'
        '<button type="submit">Connect</button></form>',
        {None: 200, "too_many": 429}.get(not_taken, 400))


def refusal(sentences, status):
    """The page with no field: what happened, and what to do."""
    return _page("".join(f"<p>{escape(one)}</p>" for one in sentences), status)
