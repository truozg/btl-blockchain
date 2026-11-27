#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -c 'import sys; assert sys.version_info >= (3,12), "This pinned environment requires Python 3.12 or newer"'
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check --requirement requirements.txt
if [[ "$(uname -s):$(uname -m)" != Linux:x86_64 ]]; then
    printf '%s\n' 'Python is installed. Install Foundry 1.5.1 and solc 0.8.30 for your platform separately.'
    exit 0
fi
mkdir -p .tools/bin
npm --cache .tools/npm-cache --prefix .tools install --no-audit --no-fund --ignore-scripts \
    @foundry-rs/forge-linux-amd64@1.5.1 @foundry-rs/anvil-linux-amd64@1.5.1 \
    @foundry-rs/cast-linux-amd64@1.5.1
for binary in forge anvil cast; do
    ln -sfn "../node_modules/@foundry-rs/${binary}-linux-amd64/bin/${binary}" ".tools/bin/${binary}"
done
compiler_url='https://raw.githubusercontent.com/ethereum/solc-bin/gh-pages/linux-amd64/solc-linux-amd64-v0.8.30+commit.73712a01'
expected_sha256='f3e987dc6ecebd4bd350c48edcbc320b46cf9e3109bd3fc3d88f1acaf4c428f7'
download=$(mktemp .tools/bin/solc.XXXXXX)
trap 'rm -f "$download"' EXIT
curl --fail --silent --show-error --location --max-time 90 "$compiler_url" --output "$download"
printf '%s  %s\n' "$expected_sha256" "$download" | sha256sum -c
chmod 755 "$download"
mv "$download" .tools/bin/solc
