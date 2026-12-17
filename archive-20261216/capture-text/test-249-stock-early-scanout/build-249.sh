#!/usr/bin/env bash
set -euo pipefail
src=/root/ms/src
out=/root/ms/out-ksu
capture=/mnt/d/capture/test-249-stock-early-scanout
work=$(mktemp -d /var/tmp/tb371fc-249-scanout.XXXXXX)
printf 'ext4 isolation: %s\n' "$work"
rel=techpack/display/msm/sde/sde_hw_sspp.c
printf '%s  %s\n' 95feb9b0e1640611ab60d1c8a194c081de8ad45a231a08f9c1ba08080a02f820 "$out/arch/arm64/boot/Image" \
    c5330c0d1cb6fe4dcb6274ea12e0669572c142846fc56076711df8e45545dbe3 "$out/Module.symvers" | sha256sum -c
cp "$out/.config" "$work/config.before"
cp "$out/Module.symvers" "$work/symvers.before"
cp "$src/$rel" "$work/source.before"
python3 -B - "$work/source.before" "$work/sde_hw_sspp.c" <<'PY'
from pathlib import Path
import sys

src, out = map(Path, sys.argv[1:])
text = src.read_text()
start = text.index("u32 sde_hw_sspp_get_source_addr(")
end = text.index("\n}\n", start)
func = text[start:end]
old = "\tu32 offset = 0;\n"
if func.count(old) != 1 or func.count("\treturn SDE_REG_READ(&ctx->hw, offset);") != 1:
    raise SystemExit("Unexpected scanout getter")
func = func.replace(old, "\tu32 offset;\n\tu32 address;\n")
probe = """	address = SDE_REG_READ(&ctx->hw, offset);
	pr_info("TB371FC_STOCK_SPLASH sspp=%u multirect1=%u addr=%#010x src_size=%#010x src_xy=%#010x stride0=%#010x stride1=%#010x format=%#010x unpack=%#010x opmode=%#010x\\n",
		ctx->idx, is_virtual, address,
		SDE_REG_READ(&ctx->hw, idx + (is_virtual ? SSPP_SRC_SIZE_REC1 : SSPP_SRC_SIZE)),
		SDE_REG_READ(&ctx->hw, idx + (is_virtual ? SSPP_SRC_XY_REC1 : SSPP_SRC_XY)),
		SDE_REG_READ(&ctx->hw, idx + SSPP_SRC_YSTRIDE0),
		SDE_REG_READ(&ctx->hw, idx + SSPP_SRC_YSTRIDE1),
		SDE_REG_READ(&ctx->hw, idx + (is_virtual ? SSPP_SRC_FORMAT_REC1 : SSPP_SRC_FORMAT)),
		SDE_REG_READ(&ctx->hw, idx + (is_virtual ? SSPP_SRC_UNPACK_PATTERN_REC1 : SSPP_SRC_UNPACK_PATTERN)),
		SDE_REG_READ(&ctx->hw, idx + (is_virtual ? SSPP_SRC_OP_MODE_REC1 : SSPP_SRC_OP_MODE)));
	return address;"""
out.write_text(text[:start] + func.replace("\treturn SDE_REG_READ(&ctx->hw, offset);", probe) + text[end:])
PY
if diff -u --label "a/$rel" "$work/source.before" --label "b/$rel" "$work/sde_hw_sspp.c" > "$capture/stock-scanout-readonly.patch"; then
    echo 'Probe source unexpectedly unchanged' >&2
    exit 1
else
    test "$?" = 1
fi
mkdir "$work/out-lower" "$work/out-upper" "$work/out-work"
export PATH="/usr/lib/llvm-21/bin:$PATH"
export KBUILD_BUILD_USER=tb371fc-offline
export KBUILD_BUILD_HOST=r108-force-rek-keyboard-bias-wake-idle-ab
export KBUILD_BUILD_VERSION=53
export KBUILD_BUILD_TIMESTAMP='Sun Nov 22 2026 20:30:00 +0800'
unshare --mount --propagation private bash -s -- "$src" "$out" "$rel" "$work" "$capture" <<'NS'
set -euo pipefail
src=$1
out=$2
rel=$3
work=$4
capture=$5
mount --bind "$out" "$work/out-lower"
mount -o remount,bind,ro "$work/out-lower"
mount -t overlay overlay -o "lowerdir=$work/out-lower,upperdir=$work/out-upper,workdir=$work/out-work" "$out"
mount --bind "$work/sde_hw_sspp.c" "$src/$rel"
mount -o remount,bind,ro "$src/$rel"
flags="-Wno-error -Wno-error=strict-prototypes -Wno-error=implicit-int -Wno-error=incompatible-pointer-types -Wno-error=date-time -include $src/drivers/staging/fw-api/fw/p226_compat.h"
make -C "$src" --output-sync=target -j12 O="$out" ARCH=arm64 CC=clang CLANG_TRIPLE=aarch64-linux-gnu- \
    CROSS_COMPILE=aarch64-linux-gnu- AS=aarch64-linux-gnu-as LOCALVERSION= KCFLAGS="$flags" DYNAMIC_SINGLE_CHIP=qca6390 Image
cmp "$work/config.before" "$out/.config"
cmp <(sort "$work/symvers.before") <(sort "$out/Module.symvers")
grep -aFq 'TB371FC_STOCK_SPLASH sspp=' "$out/arch/arm64/boot/Image"
install -m0644 "$out/arch/arm64/boot/Image" "$capture/Image"
(cd "$capture"; sha256sum Image > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
NS
printf '%s  %s\n' 95feb9b0e1640611ab60d1c8a194c081de8ad45a231a08f9c1ba08080a02f820 "$out/arch/arm64/boot/Image" \
    c5330c0d1cb6fe4dcb6274ea12e0669572c142846fc56076711df8e45545dbe3 "$out/Module.symvers" | sha256sum -c
cmp "$work/source.before" "$src/$rel"
