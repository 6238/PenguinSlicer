"""R2's S3 keys derived from a Cloudflare API token, as Cloudflare documents it: the access key
id is the token's id, the secret access key the SHA-256 of the token's value
(docs/orchestration/phase-3/research/cloudflare-docs-brief.md; used in the R2 trial,
trials/r2.md). The owner's decision of Sat 2026-12-05: the agents read the log bucket with
the Cloudflare token they already hold (`POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`, with
`POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID` for the endpoint), not a credential of its own. That
token can also write to and empty every R2 bucket of the account and edit the zone's DNS; the
owner accepted that cost.

The token's id is read from Cloudflare's check of the token: a user's token at
`/user/tokens/verify`, an account's under the account (BELIEVED, Cloudflare's documentation),
the second asked when the first refuses. Nothing here prints the token or the secret.
"""

import hashlib

import httpx

TOKEN_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN"
ACCOUNT_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"
API = "https://api.cloudflare.com/client/v4"
#: Cloudflare refuses a client library's default user agent (SEEN, trials/railway.md, D).
USER_AGENT = "penguinslicer-front/1"
TIMEOUT_S = 30


class TokenRefused(Exception):
    """Cloudflare did not give the token's id; the message is plain and holds no secret."""


def endpoint_of(account):
    return f"https://{account}.r2.cloudflarestorage.com"


def s3_keys(token, account, *, transport=None):
    """(access key id, secret access key, endpoint) for `token` of `account`."""
    with httpx.Client(transport=transport, timeout=TIMEOUT_S,
                      headers={"User-Agent": USER_AGENT,
                               "Authorization": f"Bearer {token}"}) as client:
        token_id = None
        for path in ("/user/tokens/verify", f"/accounts/{account}/tokens/verify"):
            try:
                answer = client.get(API + path)
                body = answer.json() if answer.status_code == 200 else {}
            except (httpx.HTTPError, ValueError):
                body = {}
            result = body.get("result") if isinstance(body, dict) else None
            if isinstance(result, dict) and isinstance(result.get("id"), str):
                token_id = result["id"]
                break
    if token_id is None:
        raise TokenRefused(f"Cloudflare's check of {TOKEN_VARIABLE} gave no id: the token is "
                           "not valid, or Cloudflare did not answer")
    return token_id, hashlib.sha256(token.encode()).hexdigest(), endpoint_of(account)
