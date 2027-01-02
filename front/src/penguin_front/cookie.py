"""The cookie: the whole of a sign-in, encrypted and authenticated with the cookie key
(README-details.md, "The cookie").

The cookie holds the user's Onshape id and name, each of their groups by id and name in a
fixed order, the two tokens Onshape issued (none for the development identity), the time of
its last use, the time its groups were last read and a format number, as one JSON object. `CookieKey.seal` encrypts it with
AES-256-GCM under a key derived from the cookie key by HKDF-SHA256, a fresh 12-byte random
nonce each time, and writes nonce and ciphertext as unpadded base64url; `CookieKey.open`
gives the `Identity` back, or None for anything that is not a cookie this front server made
and can still read: text of the wrong form, a cookie changed by one bit, one made with
another key, one of a format it does not read, or one unused for `COOKIE_LIFETIME_S`.
Nothing about a sign-in is kept on the server.
"""

import base64
import binascii
import json
import os
from dataclasses import dataclass, replace

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

#: The cookie's name on one machine. Hosted it carries `HOSTED_PREFIX` (`cookie_name`).
COOKIE_NAME = "penguinslicer"
#: The prefix a hosted cookie's name carries: a browser accepts a cookie of that name only
#: from the address itself (`Secure`, `Path=/`, no `Domain`), so no other site of the zone
#: `popcornpenguins.com` can set it for the whole zone and put a user into another sign-in.
HOSTED_PREFIX = "__Host-"
#: A sign-in lasts thirty days from its last use.
COOKIE_LIFETIME_S = 2_592_000
#: An answer moves the thirty days on only when more than a day has passed since the
#: cookie's last-use time, so that most answers carry no Set-Cookie.
COOKIE_EXTEND_AFTER_S = 86_400
#: The line a cookie (`name=value`) stays under: the user's groups are kept, in Onshape's
#: order, only for as long as the cookie stays under it, the rest dropped (`seal_fitted`),
#: since browsers drop a cookie over about 4 kB without a word. A cookie set at or over it
#: (a first group that alone passes it, which is always kept) writes a line with its size.
COOKIE_SIZE_LINE_BYTES = 3_800
#: The cookie's format. A cookie of every format up to this one is read.
COOKIE_FORMAT = 1
#: The name of a user's own configuration, which the cookie never holds.
ONLY_ME = "Only me"
#: What the key is derived for, so the same secret could never serve as another key.
_KEY_INFO = b"penguinslicer cookie key"
_NONCE_BYTES = 12
#: A cookie longer than this is no cookie of ours: far above any a browser keeps.
_MAX_TEXT = 8_192


@dataclass(frozen=True)
class Identity:
    """Who is signed in: the user key and name, the groups as (id, name) pairs in their
    fixed order, Onshape's tokens (None for the development identity), the cookie's
    last-use time in whole seconds since the epoch, and when the groups were last read from
    Onshape (None in a cookie that does not say)."""

    user_id: str
    user_name: str
    groups: tuple
    tokens: dict | None
    used_at: int
    groups_read_at: int | None = None

    def used(self, moment):
        """The same sign-in, last used at `moment`."""
        return replace(self, used_at=int(moment))

    @property
    def configurations(self):
        """What the user can use, as (id, name) pairs in the order every menu keeps: Only me,
        whose id is the user's own, then the Onshape groups. The cookie's groups of a user in
        no Onshape group are that user alone, so they have only Only me."""
        return ((self.user_id, ONLY_ME),
                *(group for group in self.groups if group[0] != self.user_id))

    def group_name(self, group_id):
        """The name of the configuration `group_id`, or None when it is none of the user's."""
        return dict(self.configurations).get(group_id)


def _aead(secret, info=_KEY_INFO):
    material = secret.encode() if isinstance(secret, str) else bytes(secret)
    return AESGCM(HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                       info=info).derive(material))


class CookieKey:
    """The cookie key: `secret` is the setting's text, or bytes made at start. `previous`,
    from phase 3, is the previous cookie key, kept for reading only during a replacement: a
    cookie is sealed with `secret` alone and opened with either (README-details.md, "Two
    cookie keys, and replacing one")."""

    def __init__(self, secret, previous=None):
        self._secrets = (secret, previous)
        self._aead = _aead(secret)
        self._previous = None if previous is None else _aead(previous)

    def under(self, info):
        """A key of the same form, current and previous, derived from the same secrets for
        another use, which `info` (bytes) names: neither opens what the other sealed."""
        other = CookieKey(*self._secrets)
        other._aead, other._previous = (None if secret is None else _aead(secret, info)
                                        for secret in self._secrets)
        return other

    def seal(self, identity):
        return self.seal_fields({
            "format": COOKIE_FORMAT,
            "user": {"id": identity.user_id, "name": identity.user_name},
            "groups": [{"id": gid, "name": name} for gid, name in identity.groups],
            "tokens": identity.tokens,
            "used_at": identity.used_at,
            **({} if identity.groups_read_at is None
               else {"groups_read_at": identity.groups_read_at}),
        })

    def seal_fitted(self, identity, name=COOKIE_NAME):
        """(the sealed cookie, the identity it holds): the user's groups kept in their order
        for as long as the cookie (`name=value`, under the `name` it is set with) stays under
        `COOKIE_SIZE_LINE_BYTES`, the rest dropped; the first group is always kept, even when
        it alone takes the cookie past the line, so that a sign-in never ends with no group.
        A sealed cookie's length depends on the fields alone, never on its random nonce, so
        the number kept is the most whose cookie is under the line."""
        def sealed(count):
            kept = replace(identity, groups=identity.groups[:count])
            return self.seal(kept), kept

        value, kept = sealed(len(identity.groups))
        if cookie_size(value, name) < COOKIE_SIZE_LINE_BYTES or len(identity.groups) == 1:
            return value, kept
        # The most groups whose cookie is under the line, at least one: `low` always fits
        # (or is the one group that is always kept), `high` never does.
        low, high = 1, len(identity.groups)
        while high - low > 1:
            middle = (low + high) // 2
            if cookie_size(sealed(middle)[0], name) < COOKIE_SIZE_LINE_BYTES:
                low = middle
            else:
                high = middle
        return sealed(low)

    def seal_fields(self, fields):
        return self.seal_bytes(json.dumps(fields, separators=(",", ":")).encode())

    def seal_bytes(self, plain):
        nonce = os.urandom(_NONCE_BYTES)
        sealed = nonce + self._aead.encrypt(nonce, plain, None)
        return base64.urlsafe_b64encode(sealed).decode().rstrip("=")

    def open(self, text, now):
        """The `Identity` the cookie holds, or None if it is no sign-in at `now`."""
        return self.open_noting_key(text, now)[0]

    def open_noting_key(self, text, now):
        """(the `Identity` the cookie holds or None, whether only the previous key read it)."""
        fields, previous = self.open_fields(text)
        identity = None if fields is None else _identity(fields)
        if identity is None or now - identity.used_at >= COOKIE_LIFETIME_S:
            return None, False
        return identity, previous

    def open_fields(self, text):
        """(the JSON value sealed in `text` or None, whether only the previous key read it):
        the current key is tried first, then the previous one."""
        if not text or len(text) > _MAX_TEXT or not text.isascii():
            return None, False
        try:
            sealed = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
        except (binascii.Error, ValueError):
            return None, False
        if len(sealed) <= _NONCE_BYTES:
            return None, False
        for aead, previous in ((self._aead, False), (self._previous, True)):
            if aead is None:
                continue
            try:
                plain = aead.decrypt(sealed[:_NONCE_BYTES], sealed[_NONCE_BYTES:], None)
            except InvalidTag:
                continue
            try:
                return json.loads(plain), previous
            except ValueError:
                return None, False
        return None, False


def cookie_name(hosted, name=COOKIE_NAME):
    """The name a cookie of the front server's is set and read under: `name` on one machine,
    and with `HOSTED_PREFIX` when hosted (an `https` `PENGUIN_BASE_URL`)."""
    return HOSTED_PREFIX + name if hosted else name


def cookie_size(value, name=COOKIE_NAME):
    """The size of the cookie holding `value`, as a browser counts it: `name=value`."""
    return len(name) + 1 + len(value)


def _text(value):
    return isinstance(value, str) and value != ""


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _identity(fields):
    """The `Identity` of a cookie's opened fields, or None for a format or shape this front
    server does not read."""
    if not isinstance(fields, dict):
        return None
    format_number, user, groups = fields.get("format"), fields.get("user"), fields.get("groups")
    if not _whole(format_number) or not 1 <= format_number <= COOKIE_FORMAT \
            or not _whole(fields.get("used_at")) or not isinstance(user, dict) \
            or not _text(user.get("id")) or not isinstance(user.get("name"), str) \
            or not isinstance(groups, list) or not groups \
            or not all(isinstance(g, dict) and _text(g.get("id")) and
                       isinstance(g.get("name"), str) for g in groups):
        return None
    tokens, read_at = fields.get("tokens"), fields.get("groups_read_at")
    return Identity(user["id"], user["name"], tuple((g["id"], g["name"]) for g in groups),
                    tokens if isinstance(tokens, dict) else None, fields["used_at"],
                    read_at if _whole(read_at) else None)
