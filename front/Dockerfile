# The front server's image (front/README-details.md, "Running hosted", "The image").
#
# Built with the repository's root as its context, as Railway builds it when given the root
# and this file's path (RAILWAY_DOCKERFILE_PATH=front/Dockerfile):
#
#     docker build -f front/Dockerfile --build-arg PENGUIN_RELEASE_COMMIT=$(git rev-parse HEAD) .
#
# It holds the wizard's built files, the front server with printer delivery's relay (a path
# dependency, delivery/relay/), the folder of the connector version it serves
# (front/connector-version/), and the plate engine with Node to run it: wizard/engine/ and the
# wizard's own code it uses, wizard/src/, as they are in the checkout. It reads nothing of contracts/ at run time, so holds none of it.

# The wizard's built files: the build is the wizard's own script, on Python's standard library.
# From phase 4 it takes the Onshape integration's browser half, onshape/src/, as a third source
# (and writes its folder open/, the small scripts served without a sign-in); nothing else of
# onshape/ is copied.
FROM python:3.12-slim-bookworm AS wizard
WORKDIR /build
COPY wizard/build.py wizard/build.py
COPY wizard/src wizard/src
COPY wizard/vendor wizard/vendor
COPY onshape/src onshape/src
RUN python wizard/build.py

# Node for the plate engine, the one program of it: from Node's own image of the same Debian.
FROM node:24.19.0-bookworm-slim AS node

FROM python:3.12-slim-bookworm
# uv at the version the repository is worked with, to install from front/uv.lock as it is.
RUN pip install --no-cache-dir uv==0.8.14
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.12 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# The checkout's own layout, which the lock's path to the relay and the front server's
# defaults (wizard/dist/ beside front/) both read.
COPY delivery/relay delivery/relay
COPY front/pyproject.toml front/uv.lock front/README.md front/
COPY front/src front/src
RUN uv sync --frozen --no-dev --project front && rm -rf /root/.cache
COPY front/connector-version front/connector-version
COPY delivery/connector-rust/public-keys.txt delivery/connector-rust/public-keys.txt
COPY --from=wizard /build/wizard/dist wizard/dist
COPY wizard/engine wizard/engine
COPY wizard/src wizard/src
# At the path deploy/settings.toml gives as PENGUIN_ENGINE; run once, so that an image whose
# Debian lacks a library Node needs fails here and not at a start.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
RUN node --version

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin penguin

# The version, `YYYYMMDDTHHMMSSZ-<commit>`: the moment of this build in UTC, then the first
# seven characters of the commit built. The commit is PENGUIN_RELEASE_COMMIT, the variable the
# deploy command sets on the service at Railway (which passes a service variable to a build
# that declares it as an argument), else RAILWAY_GIT_COMMIT_SHA (Railway's, for a build from
# GitHub), else 0000000; and 0000000 too when the one given is shorter than seven characters
# or not of hexadecimal digits. Declared last, so a new commit rebuilds only this step.
ARG PENGUIN_RELEASE_COMMIT=
ARG RAILWAY_GIT_COMMIT_SHA=
RUN commit="${PENGUIN_RELEASE_COMMIT:-${RAILWAY_GIT_COMMIT_SHA:-0000000}}" \
    && commit="$(printf '%s' "$commit" | cut -c1-7 | tr 'A-F' 'a-f')" \
    && case "$commit" in [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]) ;; *) commit=0000000 ;; esac \
    && printf '%s-%s\n' "$(date -u +%Y%m%dT%H%M%SZ)" "$commit" > /app/release-version

USER penguin
EXPOSE 8600
# Railway gives the port in PORT (8080, seen) and asks GET /health on it, over IPv6, before it
# sends traffic, which its edge sends over IPv4: `--host ::` listens on both. The shell only
# reads the two values and is replaced (exec) by the front server, which is then sent
# Railway's SIGTERM itself: as process 1, or as process 2 under Railway's own wrapper once a
# draining time is set (seen). The development identity is never set here.
CMD ["/bin/sh", "-c", "export PENGUIN_VERSION=\"${PENGUIN_VERSION:-$(cat /app/release-version)}\" && exec /app/front/.venv/bin/python -m penguin_front serve --host :: --port \"${PORT:-8600}\""]
