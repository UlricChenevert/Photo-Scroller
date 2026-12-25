#!/usr/bin/env bash
# Packs dist/photo-scroller into .deb and .rpm files in dist/packages, for this processor type.
set -euo pipefail
cd "$(dirname "$0")/.."

NFPM_VERSION=2.49.2
case "$(uname -m)" in
    x86_64)
        PACKAGE_ARCH=amd64
        nfpm_arch=x86_64
        nfpm_sha256=494554fc9105c0bcea5c5e8e6cb9b4ac155ff5b22f27501c9e9e8d8803ca1c15
        ;;
    aarch64)
        PACKAGE_ARCH=arm64
        nfpm_arch=arm64
        nfpm_sha256=c8fbda66464c76d0dff238ac6edbca5d818c14b333a10611f7dd9a492b7cefde
        ;;
    *)
        echo "Unsupported processor type: $(uname -m)" >&2
        exit 1
        ;;
esac

if [ ! -f dist/photo-scroller ]; then
    echo "Run Tools/build_exe.sh first." >&2
    exit 1
fi
PACKAGE_VERSION=$(.venv/bin/python -c 'from scripts.version import VERSION; print(VERSION)')
export PACKAGE_ARCH PACKAGE_VERSION

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fsSL -o "$work/nfpm.tar.gz" \
    "https://github.com/goreleaser/nfpm/releases/download/v${NFPM_VERSION}/nfpm_${NFPM_VERSION}_Linux_${nfpm_arch}.tar.gz"
echo "$nfpm_sha256  $work/nfpm.tar.gz" | sha256sum --check --quiet
tar -xzf "$work/nfpm.tar.gz" -C "$work" nfpm

mkdir -p dist/packages
for format in deb rpm; do
    "$work/nfpm" package --config packaging/nfpm.yaml --packager "$format" --target dist/packages/
done
