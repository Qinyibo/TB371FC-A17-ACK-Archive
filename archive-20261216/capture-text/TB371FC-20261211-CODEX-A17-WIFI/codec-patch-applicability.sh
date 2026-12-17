#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
r=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-qpr2-sprint/TB371FC-Kernel-Evolution
v="$p/external/v4l2_codec2"
git -C "$v" status --short
git -C "$v" log -3 --oneline
for patch in "$r"/patches/diagnostic/codec2-v4l2-{unknown-coded-size,fix-noshow-and-dmabuf-slot-reuse,decoder-buffer-lifetime}.patch; do
    printf 'Checking %s\n' "$patch"
    if git -C "$v" apply --check "$patch"; then
        echo 'Applies to current A17 checkout'
    elif git -C "$v" apply --reverse --check "$patch"; then
        echo 'Already applied in current A17 checkout'
    fi
done
grep -m 3 -n -F libv4l2_codec2_v4l2 "$p/out/build-tb371fc.ninja"