#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-200-ack-short-cmdline-normal
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
seed=/mnt/d/capture/test-190-ack-direct-ufs-probe
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-200-short-cmdline.XXXXXX)
cd "$work"
(cd "$seed"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$seed/test-190.img" --out seed > before.header
python3 -B - <<'PY'
from pathlib import Path
lines = dict(line.split(": ", 1) for line in Path("before.header").read_text().splitlines() if ": " in line)
old = (lines["command line args"] + lines["additional command line args"]).split()
keep = set(("rdinit", "raid", "clk_ignore_unused", "panic", "loglevel", "tb371fc.pon-bootloader",
            "androidboot.hardware", "androidboot.fstab_suffix", "androidboot.slot_suffix",
            "qcom_wdt.arm_at_probe", "watchdog.open_timeout", "androidboot.selinux",
            "androidboot.tb371fc_usb_adb", "cpuidle.off", "cpufreq.off", "tb371fc_dsi_delay_ms",
            "mem", "lsm", "printk.devkmsg"))
args = [arg for arg in old if arg.split("=", 1)[0] in keep or arg == "console=ttyGS0"]
assert len({arg.split("=", 1)[0] for arg in args}) >= 18
args.append("androidboot.tb371fc_boot_probe=200")
cmdline = " ".join(args)
print(cmdline, len(cmdline))
assert len(cmdline) <= 511
Path("cmdline").write_text(cmdline)
PY
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel seed/kernel --dtb seed/dtb --ramdisk seed/ramdisk \
    --cmdline "$(cat cmdline)" --output test-200.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-200.img --out readback > "$dst/unpack.log"
for section in kernel ramdisk dtb; do cmp "seed/$section" "readback/$section"; done
test "$(sed -n 's/^additional command line args: //p' "$dst/unpack.log")" = ''
test "$(sed -n 's/^command line args: //p' "$dst/unpack.log")" = "$(cat cmdline)"
install -m 0644 test-200.img "$dst/test-200.img"
(cd "$dst"; sha256sum test-200.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-200.img" > "$dst/inspect.json"
