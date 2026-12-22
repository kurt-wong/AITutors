#!/usr/bin/env bash
# Offline image loader for the NAS. Never runs docker pull or docker build.
set -euo pipefail

BUNDLE_DIR="${1:-/volume1/AITutor/deploy/images}"
DOCKER_BIN="${DOCKER_BIN:-/usr/local/bin/docker}"

cd "$BUNDLE_DIR"
if [ ! -f images-manifest.json ]; then
  echo "images-manifest.json missing in $BUNDLE_DIR" >&2
  exit 1
fi

for sha_file in *.tar.sha256; do
  [ -e "$sha_file" ] || continue
  echo "verifying $sha_file"
  sha256sum -c "$sha_file"
done

for tar_file in *.tar; do
  [ -e "$tar_file" ] || continue
  echo "loading $tar_file"
  "$DOCKER_BIN" load -i "$tar_file"
done

echo "checking required local images"
for image in nginx:1.27-alpine postgres:16.15 redis:8.10.1-alpine \
  quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z; do
  "$DOCKER_BIN" image inspect "$image" >/dev/null
done
echo "offline image load complete"
