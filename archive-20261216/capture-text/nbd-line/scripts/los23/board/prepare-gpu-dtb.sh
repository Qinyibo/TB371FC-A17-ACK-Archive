#!/usr/bin/env bash
set -euo pipefail
base=/hy-tmp/tb371fc-migration
old=$base/runs/tianma-device01-73193d6
with_touch=$base/runs/tianma-touch-device01-73193d6
run=$base/runs/adreno-device01-73193d6
src=$old/linux/source
out=$old/linux/out
qcom=arch/arm64/boot/dts/qcom
name=sm8250-lenovo-tb371fc-kexec-touch-adreno
export PATH=/usr/lib/llvm-21/bin:$PATH ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1 KCONFIG_NOTIMESTAMP=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$src" show -s --format=%cD HEAD)
export KBUILD_BUILD_TIMESTAMP
cat > "$src/$qcom/$name.dts" <<'EOF'
// SPDX-License-Identifier: BSD-3-Clause
#include "sm8250-lenovo-tb371fc-kexec-touch.dts"

&gmu {
	status = "okay";
};

&gpu {
	status = "okay";

	zap-shader {
		firmware-name = "qcom/sm8250/lenovo/tb371fc/a650_zap.mdt";
	};
};
EOF
CCACHE_DIR="$base/ccache" make -C "$src" O="$out" CC='ccache clang' -j 12 "qcom/$name.dtb" > "$run/dtb-build.log" 2>&1 || { tail -36 "$run/dtb-build.log"; exit 1; }
board=$out/$qcom/$name.dtb
touch_node=$(cat "$with_touch/touch-node.txt")
test "$(fdtget -ts "$board" "$touch_node" firmware-name)" = novatek_ts_tm_fw_6.bin
cp -a "$with_touch/project" "$run/project"
# The touch profile has already declared both parent directories.
sed -i -e '\|^dir /lib 0755 0 0$|d' -e '\|^dir /lib/firmware 0755 0 0$|d' "$run/project/scripts/tb371fc-adreno-firmware-files.sh"
variant=$run/linux-adreno
mkdir -p "$variant/out/$qcom" "$variant/out/usr"
ln -s "$out/arch/arm64/boot/Image" "$variant/out/arch/arm64/boot/Image"
ln -s "$out/usr/gen_init_cpio" "$variant/out/usr/gen_init_cpio"
ln -s "$board" "$variant/out/$qcom/sm8250-lenovo-tb371fc-kexec-source.dtb"
ln -s "$old/linux/tb371fc-reboot" "$old/linux/memory-audit.json" "$variant/"
python3 - "$old/linux/build.sha256" "$board" "$variant/build.sha256" <<'PY'
import hashlib
from pathlib import Path
import sys
old, board, output = map(Path, sys.argv[1:])
lines = old.read_text().splitlines()
assert sum(line.endswith('/sm8250-lenovo-tb371fc-kexec-source.dtb') for line in lines) == 1
output.write_text(''.join((f'{hashlib.sha256(board.read_bytes()).hexdigest()}  {board}' if line.endswith('/sm8250-lenovo-tb371fc-kexec-source.dtb') else line) + '\n' for line in lines))
PY
python3 "$run/project/scripts/verify-tb371fc-linux618-source.py" "$variant/out/arch/arm64/boot/Image" "$board" "$variant/memory-audit.json" --display tianma --adreno
