#!/bin/sh
# The slice container image's checks (make -C slice image-check): they run the image with
# docker, so they are not part of the fast suite. What each shows that no faster test can:
#
# 1. answers:   the image's start command runs one slice service that answers on port 8640
#               over IPv4 and, where the docker network has IPv6, over IPv6: the start
#               command, the users and the listening address as built, which the fast suite
#               cannot run.
# 2. confined:  check_confinement.py, run inside that container as the slice service: the
#               processes run as the intended users with only the intended capabilities, and
#               a stand-in Orca that tries to write outside its scratch folder is refused
#               (the fast suite has one user and no capabilities).
# 3. slices:    smoke_slice.py, the real Orca slicing the sample part as its own user, with
#               only its scratch folder to write in.
# 4. stops:     docker stop sends SIGTERM to PID 1, as Railway does at a deploy: the slice
#               service writes slice_service_stopped and the container exits 0, so the stop
#               already built works under tini in the image.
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

# 1. answers. The slice service writes slice_service_started once it listens; wait for that
# line (a hang guard of 60 s, which only a service that never starts meets).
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
if docker exec "$NAME" curl -fsS -o /dev/null http://127.0.0.1:8640/slices; then
    say "answers over IPv4"
else
    fail "no answer over IPv4"
fi
if docker exec "$NAME" sh -c 'grep -q "00000000000000000000000000000001" /proc/net/if_inet6'; then
    if docker exec "$NAME" curl -fsS -o /dev/null 'http://[::1]:8640/slices'; then
        say "answers over IPv6"
    else
        fail "no answer over IPv6"
    fi
else
    say "this docker network has no IPv6; the IPv6 answer is not checked here"
fi

# 2. confined, and 3. slices: as the slice service, inside the running container.
docker exec "$NAME" /app/slice/container/as-the-service.sh /app/slice/.venv/bin/python \
    /app/slice/container/check_confinement.py || fail "a check of the confinement"
docker exec "$NAME" /app/slice/container/as-the-service.sh /app/slice/.venv/bin/python \
    /app/slice/container/smoke_slice.py --work /work || fail "the real Orca did not slice as its own user"

# 4. stops.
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
