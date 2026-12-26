#!/bin/bash
# tests/vs-rust.sh [OUTDIR]: the port's gate. Drives wizard-rs and this binary through matrix.sh's
# key scripts side by side and compares every screen, stdout, stderr and exit code cell by cell.
# Env: BIN (default ./omarchy-wizard-blood), RUST (default wizard-rs's static build). ~2 minutes.
cd "$(dirname "$0")/.."
out=${1:-$(mktemp -d)}
rust=${RUST:-$HOME/Work/wizard-rs/target/x86_64-unknown-linux-musl/release/omarchy-wizard-rs}
rm -rf "$out/rust" "$out/blood"; mkdir -p "$out"
SOCK=wzrust tests/matrix.sh "$rust" "$out/rust" >/dev/null &
SOCK=wzblood tests/matrix.sh "${BIN:-./omarchy-wizard-blood}" "$out/blood" >/dev/null &
wait
# the usage line names the program
sed -i 's/omarchy-wizard-\(rs\|blood\)/omarchy-wizard/g' "$out"/*/*.txt
echo "$out"
tests/visdiff.py "$out/rust" "$out/blood"
