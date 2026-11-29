#!/usr/bin/env bash
# Prints the TinySesam version the LAST PUBLISHED paperlaiss release pins (the version a running installation has).
# Source: panel/requirements.txt at the newest `v*` tag — no hard-wired version, no date. Used by the CI job `image`
# (tests/abbild_tinysesam_upgrade.py) as OLD_TINYSESAM. Needs the tags (`git fetch --depth=1 origin 'refs/tags/v*:refs/tags/v*'`).
# Exit 1 with a message if there is no tag or no pin: a silent empty value would let the upgrade test pass on nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
tag="$(git tag --list 'v[0-9]*' --sort=-v:refname | head -n 1)"
[[ -n "$tag" ]] || { echo "no release tag found (fetch the tags first)" >&2; exit 1; }
ver="$(git show "$tag:panel/requirements.txt" | sed -n 's/^tinysesam==\([0-9][0-9.]*\).*/\1/p' | head -n 1)"
[[ -n "$ver" ]] || { echo "no tinysesam pin in panel/requirements.txt at $tag" >&2; exit 1; }
echo "$ver"
