#!/bin/sh
# The slice container image's checks with docker (make -C slice image-check), on a machine
# that has docker; not part of the fast suite. Railway builds and runs the image without
# docker here: there the same checks are check-container.sh, run from `railway ssh`, and the
# stop is read from the replaced deployment's log (slice/README-details.md, "The slice
# container's checks").
#
# 1. to 4.:  check-container.sh inside the running container (it answers over IPv4 and IPv6,
#            the confinement, a real slice as Orca's own user).
# 5. stops:  docker stop sends SIGTERM to PID 1, as Railway does at a deploy: the slice
#            service writes slice_service_stopped and the container exits 0, so the stop
#            already built works under tini in the image.
#
#   check-image.sh <image>
set -eu
IMAGE="${1:?usage: check-image.sh <image>}"
NAME="penguin-slice-check-$$"
failed=0
say() { printf '%s\n' "check-image: $*"; }
fail() { say "FAILED: $*"; failed=1; }

docker run -d --name "$NAME" "$IMAGE" >/dev/null
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT

# The slice service writes slice_service_started once it listens; wait for that line (a hang
# guard of 60 s, which only a service that never starts meets).
tries=0
until docker logs "$NAME" 2>&1 | grep -q '"slice_service_started"'; do
    tries=$((tries + 1))
    if [ "$tries" -gt 120 ] || [ "$(docker inspect -f '{{.State.Running}}' "$NAME")" != true ]; then
        docker logs "$NAME" 2>&1 | tail -20
        fail "the slice service never said it was listening"
        exit 1
    fi
    sleep 0.5
done

docker exec "$NAME" /app/slice/container/check-container.sh || failed=1

# 5. stops.
docker stop -t 30 "$NAME" >/dev/null
code="$(docker inspect -f '{{.State.ExitCode}}' "$NAME")"
if [ "$code" = 0 ] && docker logs "$NAME" 2>&1 | grep -q '"slice_service_stopped"'; then
    say "stops on SIGTERM: slice_service_stopped, exit 0"
else
    docker logs "$NAME" 2>&1 | tail -5
    fail "the stop: exit $code"
fi

[ "$failed" = 0 ] && say "every check passed"
exit "$failed"
