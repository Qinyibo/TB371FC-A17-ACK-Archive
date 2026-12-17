echo "[3/6] 准备 UFS 原生 board-ufs.dtb（导出 tb371fc_boot_chosen + 原生 UFS fstab）"
# 复用最新已验全功能 board.dtb（含全部硬件修复）
cp "$BOARD_DTB" "$OUT_DIR/work/board-ufs.dtb"
chmod u+w "$OUT_DIR/work/board-ufs.dtb"

# 导出 /chosen 的 phandle 和 /__symbols__/tb371fc_boot_chosen，并改为原生 UFS fstab
dtc -q -I dtb -O dts -o "$OUT_DIR/work/board-ufs.dts" "$OUT_DIR/work/board-ufs.dtb"
python3 - "$OUT_DIR/work/board-ufs.dts" "$OUT_DIR/work/board-ufs-patched.dts" <<'PY'
import re, sys
from pathlib import Path

dts = Path(sys.argv[1]).read_text()

# Find max existing phandle
phandles = [int(m, 16) for m in re.findall(r"phandle\s*=\s*<0x([0-9a-fA-F]+)>", dts)]
new_ph = (max(phandles) + 1) if phandles else 0x500

# Ensure /chosen has a phandle
m_chosen = re.search(r"(\n\tchosen\s*\{)(.*?)(\n\t\};)", dts, flags=re.S)
assert m_chosen, "Could not find /chosen node"
chosen_body = m_chosen.group(2)
if "phandle =" not in chosen_body:
    chosen_body = f"\n\t\tphandle = <0x{new_ph:x}>;" + chosen_body
    dts = dts[:m_chosen.start()] + m_chosen.group(1) + chosen_body + m_chosen.group(3) + dts[m_chosen.end():]
    print(f"Added phandle=0x{new_ph:x} to /chosen")

# Ensure /__symbols__ has tb371fc_boot_chosen = "/chosen";
if "__symbols__ {" in dts:
    if "tb371fc_boot_chosen" not in dts:
        dts = dts.replace("__symbols__ {", '__symbols__ {\n\t\ttb371fc_boot_chosen = "/chosen";', 1)
else:
    idx = dts.rfind("};")
    dts = dts[:idx] + '\n\t__symbols__ {\n\t\ttb371fc_boot_chosen = "/chosen";\n\t};\n};\n'

# Add stock always-on PM8150L rails (vreg_l1c 1.8V, vreg_l8c 1.8V, vreg_l10c 3.0-3.312V) without creating a regulators-0<->regulators-1 fw_devlink cycle
if 'regulator-name = "vreg_l10c"' not in dts:
    target_hdr = 'compatible = "qcom,pm8150l-rpmh-regulators";'
    idx = dts.find(target_hdr)
    if idx != -1:
        end_line = dts.find('\n', idx)
        reg1_block = dts[idx:idx+1500]
        m_vph = re.search(r'vdd-s8-supply = <0x([0-9a-f]+)>;', reg1_block)
        if m_vph and "vdd-l1-l8-supply" not in reg1_block:
            dts = dts[:end_line+1] + f'\t\t\t\tvdd-l1-l8-supply = <0x{m_vph.group(1)}>;\n' + dts[end_line+1:]
        bob_m = re.search(r'(\n\t\t\t\tbob\s*\{[^{}]*\};)', dts[idx:])
        if bob_m:
            insert_pos = idx + bob_m.end()
            extra_ldos = """

\t\t\t\tldo1 {
\t\t\t\t\tregulator-name = "vreg_l1c";
\t\t\t\t\tregulator-min-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-max-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};

\t\t\t\tldo8 {
\t\t\t\t\tregulator-name = "vreg_l8c";
\t\t\t\t\tregulator-min-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-max-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};

\t\t\t\tldo10 {
\t\t\t\t\tregulator-name = "vreg_l10c";
\t\t\t\t\tregulator-min-microvolt = <0x2dc6c0>;
\t\t\t\t\tregulator-max-microvolt = <0x328980>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};"""
            dts = dts[:insert_pos] + extra_ldos + dts[insert_pos:]
            print("Added stock always-on PM8150L vreg_l1c/vreg_l8c/vreg_l10c AFTER bob")

# Enable AP500U active stylus (novatek,pen-support + novatek,stylus-resol-double, matching stock DTBO fragment@70)
if 'novatek,pen-support;' not in dts and 'compatible = "novatek,NVT-ts-spi";' in dts:
    dts = dts.replace(
        'compatible = "novatek,NVT-ts-spi";',
        'compatible = "novatek,NVT-ts-spi";\n\t\t\t\t\tnovatek,pen-support;\n\t\t\t\t\tnovatek,stylus-resol-double;',
        1,
    )
    print("Enabled novatek,pen-support + novatek,stylus-resol-double on touchscreen@0")

Path(sys.argv[2]).write_text(dts)
PY

dtc -q -@ -I dts -O dtb -o "$OUT_DIR/work/board-ufs.dtb" "$OUT_DIR/work/board-ufs-patched.dts"

# 更新 /firmware/android/fstab 为原生 UFS（system ext4, vendor erofs, metadata ext4, misc emmc）
BASE=/firmware/android/fstab
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /firmware/android/vbmeta parts "vbmeta,vbmeta_system,boot"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" dev "system"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" type "ext4"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" mnt_flags "ro"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" fsmgr_flags "wait,slotselect,logical,first_stage_mount"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" dev "vendor"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" type "erofs"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" mnt_flags "ro"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" fsmgr_flags "wait,slotselect,logical,first_stage_mount"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" dev "/dev/block/by-name/metadata"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" type "ext4"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" mnt_flags "noatime,nosuid,nodev"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" fsmgr_flags "wait,first_stage_mount,formattable"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" dev "/dev/block/by-name/misc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" type "emmc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" mnt_flags "defaults"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" fsmgr_flags "defaults"

if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/adsp.mdt" ]; then
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@17300000 status "okay"
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@17300000 firmware-name "qcom/sm8250/adsp.mdt"
    echo "DTB: enabled /soc@0/remoteproc@17300000 (firmware-name=qcom/sm8250/adsp.mdt)"
fi
if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/slpi.mdt" ]; then
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@5c00000 status "okay"
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@5c00000 firmware-name "qcom/sm8250/slpi.mdt"
    echo "DTB: enabled /soc@0/remoteproc@5c00000 (firmware-name=qcom/sm8250/slpi.mdt)"
fi

if [ "$ENABLE_VENUS" = "1" ]; then
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/clock-controller@abf0000 status okay
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/video-codec@aa00000 status okay
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/video-codec@aa00000 firmware-name "$VENUS_FW_NAME"
fi

# 启用 POGO 磁吸键盘 (qupv3_se13_i2c -> i2c@a94000, I2C-HID 0x60, IRQ GPIO 110 LEVEL_LOW)
TLMM_PH=$(fdtget -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/pinctrl@f100000 phandle)
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000 clock-frequency 1000000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 compatible "hid-over-i2c"
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 reg 60
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 interrupt-parent "${TLMM_PH}"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 interrupts 110 8
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 reset-gpios "${TLMM_PH}" 72 1
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 wake-gpios "${TLMM_PH}" 6c 0
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 hid-descr-addr 1
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 post-power-on-delay-ms 100
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 post-reset-deassert-delay-ms 120
echo "DTB: enabled POGO I2C-HID keyboard@60 on i2c@a94000 (tlmm=0x${TLMM_PH}, irq=110, rst=114, wake=108)"

# 离线 fdtoverlay 合并测试，验证 R108 叠加行为 100% 合法
# Opt-in, diagnostic-only: port the proven QS TDM pins without enabling
# amplifiers or selecting an Android audio route. This never flashes.
if [ "${QS_PINMUX_DIAG:-0}" = 1 ]; then
    qs_in="$OUT_DIR/work/board-ufs.dtb"
    qs_out="$OUT_DIR/work/board-ufs-qs-pinmux.dtb"
    qs_hash="$(sha256sum "$qs_in")"
    python3 "$REPO/scripts/los23/native/port-qs-diagnostic-pinmux.py" \
        "$qs_in" "$qs_out" --input-sha256 "${qs_hash%% *}"
    mv -- "$qs_out" "$qs_in"
fi

fdtoverlay -i "$OUT_DIR/work/board-ufs.dtb" -o "$OUT_DIR/work/merged-test.dtb" "$OUT_DIR/work/ordinary-boot.dtbo"
test "$(fdtget -ts "$OUT_DIR/work/merged-test.dtb" /chosen tb371fc,dtbo-control)" = "entry-2"
fdtget -ts "$OUT_DIR/work/merged-test.dtb" / compatible | grep -q "qcom,sm8250"
echo "DTB_OVERLAY_VERIFY_OK (entry-2 + qcom,sm8250)"

