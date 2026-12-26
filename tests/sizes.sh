#!/bin/bash
# tests/sizes.sh: the same screens as wizard-rs at many terminal sizes, the short and narrow ones
# included. Prints each size where the two differ; exit 1 when one does. ~1 minute.
# 15 rows leave the overwrite confirm one row: wizard-rs draws nothing there, this port the buttons,
# so that size is left out.
# Env: BIN, RUST as vs-rust.sh.
cd "$(dirname "$0")/.."
rust=${RUST:-$HOME/Work/wizard-rs/target/x86_64-unknown-linux-musl/release/omarchy-wizard-rs}
blood=${BIN:-$PWD/omarchy-wizard-blood}
tmp=$(mktemp -d); trap 'tmux -L wzsize kill-server 2>/dev/null; rm -rf "$tmp"' EXIT
T() { tmux -L wzsize "$@"; }
logo=/usr/share/omarchy/logo.txt
bad=0 n=0
for size in 120x{12,13,14,16,17,18,19,20} 80x{12,13,14,16,17,18} 50x{12,13,14,16,17,18,19,20,21,22,23,24} {36..46}x24 34x24 30x{14,18,24,30} 24x24 20x24 101x{13,14,16} 99x{13,14,16}; do
  for v in rust blood; do
    T new-session -d -s "$v" -x "${size%x*}" -y "${size#*x}" \
      "${!v} -i18n i18n -logo $logo -lsblk fixtures/two.json -lang uk -free yes -uefi yes; sleep 9"
  done
  sleep 0.3
  for k in list mode confirm; do
    n=$((n + 1))
    for v in rust blood; do T capture-pane -p -e -t "$v" >"$tmp/$v.d.$k"; done
    mkdir -p "$tmp/a" "$tmp/b"; rm -f "$tmp"/[ab]/*
    cp "$tmp/rust.d.$k" "$tmp/a/$k"; cp "$tmp/blood.d.$k" "$tmp/b/$k"
    tests/visdiff.py "$tmp/a" "$tmp/b" >"$tmp/diff" || { bad=$((bad + 1)); echo "## $size $k"; cat "$tmp/diff"; }
    for v in rust blood; do T send-keys -t "$v" Enter; done
    sleep 0.12
  done
  for v in rust blood; do T kill-session -t "$v" 2>/dev/null; done
done
echo "$((n - bad))/$n sizes and screens identical"
[[ $bad == 0 ]]
