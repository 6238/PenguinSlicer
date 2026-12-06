#!/bin/sh
# The slice service's version, written once when the image is built (slice/Dockerfile;
# slice/README-details.md, "The slice container"):
#
#   write-version.sh <file>
#
# writes `<the build moment in UTC, YYYYMMDDTHHMMSSZ>-<the commit's first 7 characters>` and a
# newline into <file>. The commit is PENGUIN_RELEASE_COMMIT, the variable the deploy command
# sets on the service at Railway and Railway passes to the build; failing that,
# RAILWAY_GIT_COMMIT_SHA, which Railway gives a build it made from GitHub itself; failing
# both, or for a value that is not at least 7 hexadecimal digits, 0000000. Capitals are made
# small. The start command (as-the-service.sh) reads the file into PENGUIN_VERSION.
set -eu
[ "$#" = 1 ] || { echo "usage: write-version.sh <file>" >&2; exit 2; }

commit="${PENGUIN_RELEASE_COMMIT:-${RAILWAY_GIT_COMMIT_SHA:-}}"
commit="$(printf '%s' "$commit" | tr 'A-F' 'a-f')"
case "$commit" in
    *[!0-9a-f]*|"") commit=0000000 ;;
esac
[ "${#commit}" -ge 7 ] || commit=0000000
commit="$(printf '%s' "$commit" | cut -c1-7)"
printf '%s-%s\n' "$(date -u +%Y%m%dT%H%M%SZ)" "$commit" > "$1"
