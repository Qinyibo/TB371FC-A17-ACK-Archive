#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
tree=/mnt/aosp17/aosp17-qpr2-work/external/v4l2_codec2
patches=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-qpr2-sprint/TB371FC-Kernel-Evolution/patches/diagnostic
work=$(mktemp -d /var/tmp/tb371fc-a17-venus.XXXXXX)
git -C "$tree" archive HEAD | tar -x -C "$work"
git -C "$work" init -q
git -C "$work" add .
printf 'work=%s\n' "$work"
for name in unknown-coded-size fix-noshow-and-dmabuf-slot-reuse decoder-buffer-lifetime; do
    sed -E 's/\r$//; s@([ab])/(common|components)/(V4L2(Device|DecodeComponent|Decoder)\.cpp)@\1/v4l2/\3@g; s@([ab])/components/include/v4l2_codec2/components/V4L2Decoder.h@\1/v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h@g' "$patches/codec2-v4l2-$name.patch" |
      sed -E 's@([ab])/common/include/v4l2_codec2/common/V4L2Device.h@\1/v4l2/include/v4l2_codec2/v4l2/V4L2Device.h@g' > "$work/$name.patch"
    printf 'Checking %s\n' "$name"
    if git -C "$work" apply --recount --verbose --check "$work/$name.patch"; then
        git -C "$work" apply --recount "$work/$name.patch"
    else
        printf 'Manual semantic port required for %s\n' "$name"
    fi
done
git -C "$work" diff --stat