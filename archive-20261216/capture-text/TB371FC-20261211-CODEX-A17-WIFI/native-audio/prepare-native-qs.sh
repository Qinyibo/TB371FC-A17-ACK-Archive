#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
repo=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-qpr2-sprint/TB371FC-Kernel-Evolution
k=/var/tmp/tb371fc-sync-1207-build
board=/var/tmp/tb371fc-rc12-pm8150b.iRe75C/board.dtb
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH

work=$(mktemp -d /var/tmp/tb371fc-a17-qs.XXXXXX)
cp "$repo/tools/audio/qs/tb371fc_firstcard_listen.c" "$work/"
cat > "$work/Kbuild" <<'KBUILD'
obj-m := tb371fc_firstcard_listen.o
ccflags-y += -I$(srctree)/sound/soc/qcom -I$(srctree)/sound/soc/qcom/qdsp6
KBUILD
make -j2 -C "$k/src" O="$k/out" M="$work" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
dtc -@ -I dts -O dtb -o "$work/capture.dtbo" "$d/tb371fc-wcd938x-capture.dts"
fdtoverlay -i "$board" -o "$work/board.dtb" "$work/capture.dtbo"
fdtoverlay -i "$work/board.dtb" -o "$work/board-with-slot-a-overlay.dtb" /var/tmp/tb371fc-rc12-power.zQUa4W/index-2.dtbo
path=/soc@0/remoteproc@17300000/glink-edge/apr
test "$(fdtget -t u "$work/board-with-slot-a-overlay.dtb" "$path/service@4/dais/dai@78" reg)" = 120
test "$(fdtget -t u "$work/board-with-slot-a-overlay.dtb" "$path/service@4/dais/dai@6e" reg)" = 110
test "$(fdtget -t u "$work/board-with-slot-a-overlay.dtb" "$path/service@7/dais/dai@1" direction)" = 1
modinfo "$work/tb371fc_firstcard_listen.ko"
install -m 0644 "$work/tb371fc_firstcard_listen.ko" "$k/out/sound/soc/qcom/snd-soc-qcom-sdw.ko" "$work/board.dtb" "$d/"
cp "$work/Kbuild" "$d/Kbuild"
cd "$d"
sha256sum tb371fc_firstcard_listen.ko snd-soc-qcom-sdw.ko board.dtb > SHA256SUMS
sha256sum -c SHA256SUMS
