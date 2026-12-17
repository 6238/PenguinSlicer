#!/bin/sh
# The slice container's checks, run as root inside a running slice container beside its slice
# service: on Railway from `railway ssh` (slice/README-details.md, "The slice container's
# checks"), and under docker by check-image.sh. What each shows that no faster test can:
#
# 1. answers:   the running slice service answers on port 8640 over IPv4 and IPv6 (loopback
#               of each family, and on Railway its private name over each), so the start
#               command, the users and the listening address work as built; and its health
#               route answers the version the build wrote, so the build argument and the
#               start command's reading of the version file work as built.
# 2. private:   on Railway, the service has no public domain (Railway gives a service with
#               one RAILWAY_PUBLIC_DOMAIN): the HTTP interface has no sign-in.
# 3. confined:  check_confinement.py, as the slice service: the processes run as the intended
#               users with only the intended capabilities, and a stand-in Orca that tries to
#               write outside its scratch folder is refused.
# 4. slices:    smoke_slice.py, as the slice service: the real Orca slices the sample part as
#               its own user, with only its scratch folder to write in, and then a plate of the
#               catalog's assembled printer and filament profiles as a slice job hands them to
#               Orca (a release that handed them from /tmp crashed every slice on Thu 2026-12-17).
#
# The stop on SIGTERM is seen from outside, at a stop or a deploy (check-image.sh with
# docker; on Railway, the replaced deployment's log).
#
# Run it while nothing slices: the checks start Orcas as the slice service's user, and the
# sweep after each can kill another Orca of that user.
#
#   /app/slice/container/check-container.sh
set -u
failed=0
say() { printf '%s\n' "check-container: $*"; }
fail() { say "FAILED: $*"; failed=1; }
answers() {   # answers <label> <curl options...>
    label="$1"; shift
    if curl -fsS -o /dev/null --max-time 10 "$@"; then say "answers over $label"; else fail "no answer over $label"; fi
}

# 1. answers.
answers "IPv4 (127.0.0.1)" http://127.0.0.1:8640/slices
if grep -q "00000000000000000000000000000001" /proc/net/if_inet6 2>/dev/null; then
    answers "IPv6 (::1)" 'http://[::1]:8640/slices'
else
    say "this network has no IPv6 loopback; the IPv6 answer is not checked here"
fi
if [ -n "${RAILWAY_PRIVATE_DOMAIN:-}" ]; then
    answers "IPv4 ($RAILWAY_PRIVATE_DOMAIN)" -4 "http://$RAILWAY_PRIVATE_DOMAIN:8640/slices"
    answers "IPv6 ($RAILWAY_PRIVATE_DOMAIN)" -6 "http://$RAILWAY_PRIVATE_DOMAIN:8640/slices"
fi

# 1b. its version: the health route (Railway's health check) gives the version the build wrote.
written="$(cat /app/release-version 2>/dev/null || true)"
health="$(curl -fsS --max-time 10 http://127.0.0.1:8640/health 2>/dev/null || true)"
if [ -z "$written" ]; then
    fail "the image has no version file, /app/release-version"
elif [ "$health" = "{\"version\": \"$written\"}" ]; then
    say "the health route answers its version, $written"
else
    fail "the health route answered '$health', not the version $written"
fi

# 2. private.
if [ -n "${RAILWAY_PUBLIC_DOMAIN:-}" ]; then
    fail "the slice service has a public domain, $RAILWAY_PUBLIC_DOMAIN: remove it in Railway"
elif [ -n "${RAILWAY_SERVICE_ID:-}" ]; then
    say "no public domain"
fi

# 3. confined, and 4. slices: as the slice service.
/app/slice/container/as-the-service.sh /app/slice/.venv/bin/python /app/slice/container/check_confinement.py \
    || fail "a check of the confinement"
/app/slice/container/as-the-service.sh /app/slice/.venv/bin/python /app/slice/container/smoke_slice.py --work /work \
    || fail "the real Orca did not slice as its own user"

[ "$failed" = 0 ] && say "every check passed"
exit "$failed"
