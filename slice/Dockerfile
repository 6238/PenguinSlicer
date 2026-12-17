# The slice container's image (slice/README-details.md, "The slice container"): one slice
# service process and the pinned Orca, with Orca run as a Unix user of its own.
#
# Built with the repository's root as its context, as Railway builds it:
#   docker build -f slice/Dockerfile -t penguin-slice .        (make -C slice image)
#
# Debian 13 (trixie, glibc 2.41): Orca's Ubuntu 24.04 AppImage needs glibc 2.38 or newer.
# The tag is pinned so a moved tag cannot change the C library or the Python under the
# environment; the same tag is published for x86_64 (amd64) and aarch64 (arm64).
FROM python:3.12-slim-trixie

# The runtime libraries Orca's binary links against (slice/README-details.md, "Orca Slicer"),
# the same names on amd64 and arm64; curl and ca-certificates for the install script; tini as
# PID 1 (it passes SIGTERM on to the slice service and reaps what Orca leaves). setpriv,
# which switches to the slice service's user, is util-linux's, already in the base.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl tini \
        libopengl0 libegl1 libgl1 libglx0 libglu1-mesa libgtk-3-0t64 libgdk-pixbuf-2.0-0 \
        libatk1.0-0t64 libcairo2 libcairo-gobject2 libpango-1.0-0 libpangocairo-1.0-0 \
        libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 libglib2.0-0t64 libdbus-1-3 \
        libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libwebkit2gtk-4.1-0 \
        libjavascriptcoregtk-4.1-0 libsoup-3.0-0 libsecret-1-0 libwayland-client0 libwayland-egl1 \
        libwayland-server0 libxkbcommon0 libx11-6 libxext6 libsm6 libice6 libstdc++6 libexpat1 \
        liblzma5 libmspack0t64 zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Two users with fixed ids: orca, whom Orca runs as, and penguin, the slice service, who is
# also of orca's group so that it reads and removes what Orca writes. Neither has a home or a
# shell.
RUN groupadd --gid 10002 orca \
    && useradd --uid 10002 --gid orca --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin orca \
    && groupadd --gid 10001 penguin \
    && useradd --uid 10001 --gid penguin --groups orca --no-create-home --home-dir /nonexistent \
        --shell /usr/sbin/nologin penguin

COPY --from=ghcr.io/astral-sh/uv:0.8.14 /uv /usr/local/bin/uv
ENV UV_PYTHON=/usr/local/bin/python3.12 UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1
WORKDIR /app/slice

# Orca, before the code, so a change of code does not download it again. The version and its
# checksums are stated in the install script alone (its ORCA_VERSION and SHA_ lines). Run as
# root, the script stops when Orca's binary has a library the image lacks, so the build fails
# on an unresolved library, and it runs Orca's --help.
COPY slice/scripts/install-orca.sh scripts/install-orca.sh
RUN scripts/install-orca.sh

# The environment, then the code (.dockerignore keeps slice/tools, the tests and every
# .venv out of the context).
COPY slice/pyproject.toml slice/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY slice/ ./
RUN uv sync --frozen --no-dev

# Two real slices of the sample part (alone, and as a plate of the catalog's assembled profiles),
# as root before Orca has its user: Orca runs here. Only check-container.sh runs them as two users.
RUN .venv/bin/python container/smoke_slice.py --work /tmp

# The work folder is the slice service's, passed through by Orca's group; /tmp and /var/tmp
# are the slice service's alone; no folder or file of the image is left writable by every
# user, so Orca, run as orca, can write only what the slice service shares with it.
RUN mkdir /work && chown penguin:orca /work && chmod 0710 /work \
    && chown root:penguin /tmp /var/tmp && chmod 1770 /tmp /var/tmp \
    && find / -xdev -perm -0002 \( -type d -o -type f \) -not -path /tmp -not -path /var/tmp \
        -exec chmod o-w {} + \
    && chmod -R go-w /app

# The version, `YYYYMMDDTHHMMSSZ-<commit>`: the moment of this build in UTC, then the first
# seven characters of the commit (PENGUIN_RELEASE_COMMIT, which the deploy command sets on
# the service at Railway and Railway passes to the build; failing that RAILWAY_GIT_COMMIT_SHA;
# failing both 0000000). Last, so that a new commit builds no earlier layer again.
ARG PENGUIN_RELEASE_COMMIT=
ARG RAILWAY_GIT_COMMIT_SHA=
RUN container/write-version.sh /app/release-version

ENV PENGUIN_SLICE_ORCA=/app/slice/tools/orca/orca-slicer \
    PENGUIN_SLICE_ORCA_USER=orca \
    PENGUIN_SLICE_MAX_PEAK_MB=6000

# The private network reaches the slice service on this port, over IPv6 and IPv4.
EXPOSE 8640
ENTRYPOINT ["/app/slice/container/as-the-service.sh"]
CMD ["serve"]
