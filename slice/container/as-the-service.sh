#!/bin/sh
# The slice container's start command (slice/README-details.md, "The slice container").
# It starts as root only to switch, at once, to the slice service's own user, penguin, keeping
# three capabilities and no others: CAP_SETUID and CAP_SETGID, to start Orca as its own user,
# orca, and CAP_KILL, to stop Orca's processes. setpriv then execs the command; nothing runs
# as root after it. Every file the slice service makes is its own alone (umask 077), and it
# shares with Orca's group only what one slice needs (penguin_slice.slicer.share_with_orca).
#
# Every command runs with PENGUIN_VERSION set from the image's version file, unless already set.
#
#   as-the-service.sh               the slice service: tini (PID 1, passing on SIGTERM and
#                                   reaping what Orca leaves), then one slice service
#                                   process listening on port 8640 of every address, IPv6
#                                   and IPv4, with its work folder /work
#   as-the-service.sh measure ...   the measurement of plates of rising weight
#                                   (slice/scripts/measure_plate.py --series, its files in
#                                   /work), run beside the service with `railway ssh`
#   as-the-service.sh <command>     any other command, as the slice service's user
set -eu
umask 077

# The slice service's version, from the file the image's build wrote (write-version.sh),
# unless the environment already gives one; empty when there is no file.
PENGUIN_VERSION="${PENGUIN_VERSION:-$(cat /app/release-version 2>/dev/null || true)}"
export PENGUIN_VERSION

PYTHON=/app/slice/.venv/bin/python
case "${1:-serve}" in
    serve)
        [ "$#" -gt 0 ] && shift
        set -- /usr/bin/tini -s -- "$PYTHON" -m penguin_slice serve --work /work --host :: --port 8640 "$@" ;;
    measure)
        shift
        set -- "$PYTHON" /app/slice/scripts/measure_plate.py --series --work /work "$@" ;;
esac

if [ "$(id -u)" != 0 ]; then
    echo "as-the-service.sh: started as $(id -un), not root: it cannot switch to the slice service's user" >&2
    exit 1
fi
CAPS=-all,+kill,+setgid,+setuid
exec /usr/bin/setpriv --reuid=penguin --regid=penguin --init-groups \
    --inh-caps="$CAPS" --ambient-caps="$CAPS" --bounding-set="$CAPS" -- "$@"
