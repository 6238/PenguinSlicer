#!/bin/sh
# Signs the version of PenguinSlicer's printer connector that waits for a signature, so that
# printer connectors take it as an update. Run it with no arguments. It needs minisign and gh.
# The key stays in ~/.minisign/penguinslicer.key, and minisign asks for its password.
set -eu

server=https://penguinslicer.popcornpenguins.com
repository=6238/PenguinSlicer
key=$HOME/.minisign/penguinslicer.key
last=$HOME/.minisign/penguinslicer-last-signed    # the commit of the version signed last

folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
cd "$folder"

# What waits: version.json names the version, and the size and SHA-256 of each system's file.
status=$(curl -sS --max-filesize 65536 -o version.json -w '%{http_code}' "$server/connector/waiting")
if [ "$status" = 204 ]; then
    echo "No connector version waits for a signature."
    exit 0
elif [ "$status" != 200 ]; then
    echo "PenguinSlicer answered $status. Nothing was signed." >&2
    exit 1
fi

value() { sed -n "s/^ *\"$1\": \"\([0-9A-Za-z:-]*\)\".*/\1/p" version.json; }

# Only GitHub's own build of main is signed, whatever the server sent. GitHub's certificate names
# the commit whose code was built, by that commit's own workflow.
commit=$(gh attestation verify version.json --repo "$repository" \
    --cert-identity "https://github.com/$repository/.github/workflows/connector.yml@refs/heads/main" \
    --format json --jq '.[0].verificationResult.signature.certificate.sourceRepositoryDigest') || commit=
if [ -z "$commit" ] || [ "$(value commit)" != "$commit" ]; then
    echo "GitHub does not confirm that it built this from main. Nothing was signed." >&2
    exit 1
fi

built=$(date -j -u -f '%Y-%m-%dT%H:%M:%SZ' "$(value built)" +%s)
if [ "$built" -gt "$(date +%s)" ]; then
    echo "Its build time, $(value built), is still to come. Nothing was signed." >&2
    exit 1
fi
echo "Connector version $(value code), built $(date -r "$built" '+%a %Y-%m-%d %H:%M')."
if [ -f "$last" ]; then
    echo "All changes since the last one you signed, to the program and to what builds it:"
    echo "https://github.com/$repository/compare/$(cat "$last")...$commit"
else
    echo "You have signed none before on this Mac. All changes up to it:"
    echo "https://github.com/$repository/commits/$commit"
fi

minisign -S -s "$key" -m version.json

# The answer is one line: whether PenguinSlicer now offers this version.
status=$(curl -sS --max-filesize 65536 -o answer -w '%{http_code}' -H 'Content-Type: text/plain' \
    --data-binary @version.json.minisig "$server/connector/waiting")
LC_ALL=C tr -cd '\n -~' <answer
echo
[ "$status" = 200 ] || exit 1
echo "$commit" >"$last"
