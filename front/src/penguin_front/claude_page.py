"""The page a browser is shown when it asks for a Claude sign-in that PenguinSlicer refuses
(docs/specs/2027-01-01-claude-prints-design-details.md, "Sign-in, exactly"): what happened and what to
do. A sign-in that is made shows no page.

It holds no script, loads nothing and no other site may show it in a frame. Its one style is
in the page and is let through by its SHA-256. Its colours and sizes are the wizard's
(wizard/src/css/type.css, panel.css).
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
"""
_STYLE_HASH = base64.b64encode(hashlib.sha256(_STYLE.encode()).digest()).decode()
POLICY = (f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; base-uri 'none'; "
          "form-action 'none'; frame-ancestors 'none'")

#: What happened, and what to do.
UNKNOWN_CLIENT = ("PenguinSlicer does not know the program that opened this page.",
                  "Only Claude and Claude Code can be connected. Start again from one of them.")
NOT_A_PAGE = ("Another web page asked PenguinSlicer to connect Claude.",
              "To connect Claude, press Connect in Claude itself.")


def refusal(sentences, status):
    html = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{TITLE}</title><style>{_STYLE}</style></head>"
            f"<body><main><h1>{TITLE}</h1>"
            + "".join(f"<p>{escape(one)}</p>" for one in sentences) + "</main></body></html>\n")
    response = Response(html, status, mimetype="text/html")
    response.headers["Content-Security-Policy"] = POLICY
    return response
