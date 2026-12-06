"""What running hosted adds to the front server (README-details.md, "Running hosted"): each
bucket in the form its settings give, and the health route that Railway's health check and
the check after each deploy ask.

- **The buckets.** A bucket whose folder is set is that folder (`buckets.FolderBucket`);
  otherwise the R2 form (`r2.R2Bucket`) on the settings' endpoint and credential
  (settings.py, `_buckets`, says when).
- **`GET /health`.** No sign-in, no group, no mark, no origin and no host is checked; it
  reads nothing and calls nothing, so it costs nothing and fails for nothing but a front
  server that cannot answer at all. It answers `200` with `{"version": <the front server's
  version>}`. The web server answers no request before the start has run to its end (the
  relay started, the gathering and the sweep begun: `server._begin`), and none after the stop
  has begun, so a `200` says that this front server serves. Railway's health check asks it
  with the `Host` `healthcheck.railway.app`, and sends traffic to a new container only once
  it answers `2xx`.
"""

from flask import Blueprint, current_app

from .buckets import FolderBucket
from .context import EXTENSION
from .r2 import R2Bucket

#: The health route's path: on no path of the contract's table, outside `/api/` and
#: `/assets/` (whose requests need a sign-in), and not under `/printer/` (the relay's).
HEALTH_PATH = "/health"

routes = Blueprint("hosting", __name__)


def state_bucket(settings, clock):
    """The state bucket in the form the settings give."""
    if settings.state_dir is not None:
        return FolderBucket(settings.state_dir, clock)
    return R2Bucket(settings.r2.endpoint, settings.r2.state_bucket, settings.r2.access_key_id,
                    settings.r2.secret_access_key, clock)


def log_bucket(settings, clock):
    """The log bucket in the form the settings give."""
    if settings.log_dir is not None:
        return FolderBucket(settings.log_dir, clock)
    return R2Bucket(settings.r2.endpoint, settings.r2.log_bucket, settings.r2.access_key_id,
                    settings.r2.secret_access_key, clock)


@routes.get(HEALTH_PATH)
def health():
    return {"version": current_app.extensions[EXTENSION]["version"]}


def register(app):
    app.register_blueprint(routes)
