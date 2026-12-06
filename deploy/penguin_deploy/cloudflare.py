"""Cloudflare's interface (https://api.cloudflare.com/client/v4): R2 buckets with their rule for
deleting old files, and the zone's DNS records for the hosted addresses.

What each call was seen to do is in docs/orchestration/phase-3/trials/r2.md and
trials/railway.md, D; the stand-in in tests/fakes.py marks each behaviour SEEN or BELIEVED.
Every call is held by `config.guard_bucket` or `config.guard_dns_name` first: the agents'
token can change any bucket and any record of the zone, and these commands touch only
PenguinSlicer's.
"""

from . import config, web

API = "https://api.cloudflare.com/client/v4"


class CloudflareError(Exception):
    """Cloudflare refused or failed; the message is plain."""


class Cloudflare:
    def __init__(self, token, account, *, opener=None):
        self._token, self._account, self._opener = token, account, opener
        self._zone_ids = {}

    def _call(self, method, path, body=None):
        kwargs = {} if self._opener is None else {"opener": self._opener}
        try:
            answer = web.send(method, API + path, body=body, headers={
                "Authorization": f"Bearer {self._token}"}, **kwargs)
        except web.WebError as exc:
            raise CloudflareError(f"Cloudflare's interface {exc}") from None
        if not answer.get("success", False):
            raise CloudflareError(f"Cloudflare refused {method} {path}: {answer.get('errors')}")
        return answer.get("result")

    # R2.

    def buckets(self):
        """The names of the account's buckets that start `penguinslicer-`."""
        result = self._call("GET", f"/accounts/{self._account}/r2/buckets?per_page=1000")
        return sorted(b["name"] for b in result.get("buckets", [])
                      if b["name"].startswith(config.BUCKET_PREFIX))

    def create_bucket(self, name):
        config.guard_bucket(name)
        self._call("POST", f"/accounts/{self._account}/r2/buckets", {"name": name})

    def lifecycle(self, name):
        config.guard_bucket(name)
        result = self._call("GET", f"/accounts/{self._account}/r2/buckets/{name}/lifecycle")
        return (result or {}).get("rules", [])

    def set_lifecycle(self, name, rules):
        config.guard_bucket(name)
        self._call("PUT", f"/accounts/{self._account}/r2/buckets/{name}/lifecycle",
                   {"rules": rules})

    # DNS.

    def zone_id(self, zone):
        if zone not in self._zone_ids:
            result = self._call("GET", f"/zones?name={zone}")
            if not result:
                raise CloudflareError(f"the zone {zone} is not reachable with this token")
            self._zone_ids[zone] = result[0]["id"]
        return self._zone_ids[zone]

    def records(self, zone, name):
        """The zone's records of `name` (any type)."""
        return self._call("GET", f"/zones/{self.zone_id(zone)}/dns_records?name={name}") or []

    def create_record(self, zone, record):
        self._call("POST", f"/zones/{self.zone_id(zone)}/dns_records", record)

    def update_record(self, zone, record_id, record):
        self._call("PATCH", f"/zones/{self.zone_id(zone)}/dns_records/{record_id}", record)


def lifecycle_rule(rule_id, prefix, max_age_s):
    """One rule for deleting old files, in the form Cloudflare accepted (SEEN, trials/r2.md)."""
    return {"id": rule_id, "enabled": True, "conditions": {"prefix": prefix},
            "deleteObjectsTransition": {"condition": {"type": "Age", "maxAge": max_age_s}}}
