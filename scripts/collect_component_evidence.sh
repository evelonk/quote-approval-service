#!/bin/sh
set -eu

if [ "$#" -ne 3 ]; then
    echo "Usage: sh $0 <image> <source-commit> <report-directory>" >&2
    exit 2
fi

image=$1
commit=$2
mkdir -p "$3"
out=$(cd "$3" && pwd)
trivy=aquasec/trivy:0.76.2
syft=anchore/syft:v1.57.1
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT

docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$image" > "$out/image-id.txt"
printf '%s\n' "$commit" > "$out/checked-commit.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$out/scan-time.txt"
docker run --rm "$trivy" --version > "$out/trivy-version.txt"
docker run --rm "$syft" version > "$out/syft-version.txt"

# Analyze the resolved application packages from the release image.
mkdir "$temp/sca"
docker run --rm --network none "$image" python -m pip freeze > "$out/python-packages.txt"
cp "$out/python-packages.txt" "$temp/sca/requirements.txt"
docker save "$image" -o "$temp/image.tar"

docker run --rm -e SYFT_CHECK_FOR_APP_UPDATE=false \
    -v "$temp:/input:ro" "$syft" scan docker-archive:/input/image.tar \
    -o cyclonedx-json > "$out/image.cdx.json"

# Use one vulnerability database snapshot for both scans.
# Keep the cache writable by the runner so the EXIT trap can clean it up.
scanner_user="$(id -u):$(id -g)"
cache=${TRIVY_CACHE_DIR:-"$temp/cache"}
mkdir -p "$cache"
cache=$(cd "$cache" && pwd)
docker run --rm --user "$scanner_user" -e HOME=/tmp -v "$cache:/cache" "$trivy" --cache-dir /cache \
    image --timeout 12m --no-progress --download-db-only
docker run --rm --user "$scanner_user" -e HOME=/tmp -v "$cache:/cache" "$trivy" --cache-dir /cache \
    --version > "$out/trivy-version.txt"
docker run --rm --user "$scanner_user" -e HOME=/tmp -v "$temp:/input:ro" -v "$cache:/cache" "$trivy" \
    --cache-dir /cache fs --timeout 5m --skip-db-update --skip-version-check --scanners vuln \
    --format json /input/sca > "$out/sca.json"
docker run --rm --user "$scanner_user" -e HOME=/tmp -v "$temp:/input:ro" -v "$cache:/cache" "$trivy" \
    --cache-dir /cache image --timeout 5m --skip-db-update --skip-version-check --scanners vuln \
    --input /input/image.tar --format json > "$out/image-scan.json"
