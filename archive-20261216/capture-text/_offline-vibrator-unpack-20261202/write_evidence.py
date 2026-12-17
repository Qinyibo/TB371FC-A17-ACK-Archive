# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator")

def w(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text, encoding="utf-8", newline="\n")
    print("WROTE", rel, p.stat().st_size)

w("EVIDENCE.md", r'''# 证据账本（振动器 / haptics）

时间基准：Asia/Shanghai（UTC+8）。本文件只记录本轮在本地树和已有采集目录中亲眼看到的内容。不编造调用栈、sysfs 清单或“已经振动”的结论。

## 0. 路径、范围与基线核验

| 角色 | 路径 / 值 | 说明 |
|---|---|---|
| 主只读树 | `<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review` | `review/offline-round1`，`git rev-parse HEAD` = `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`，跟踪 `origin/review/offline-round1`。工作树另有未跟踪的 `research/`（含既有 hardware-* 目录）。本轮只新增 `research/hardware-vibrator/` |
| 仓库 | https://github.com/Qinyibo/TB371FC-Kernel-Evolution.git | |
| 同级参考树 | `<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-ack-postboot` | `exp/ack-postboot-bringup` @ `f6666c432ce10e6469ff8ca31516cefee609af94`。协调员写的 `work\offline\TB371FC-ack-postboot` 不存在 |
| 成功基线 recovery | `D:\capture\test-156-touch-panel-follower-img\tb371fc-android16-firststage.img` | 本轮 `Get-FileHash SHA256` = `056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2`（81,289,216 字节，boot v2） |
| 成功基线采集 | `D:\capture\test-156-touch-panel-follower\` | 只读。`pre185-verify.txt` 记录 cmdline 含 `mem=4608M` |
| 禁止当基线的 artifacts | `D:\capture\ack-61865-build\artifacts\SHA256SUMS` | `Image-6.18.65-tb371fc-android16-firststage` = `d62ede5f63928fccd514b48819a0881d34318ffd12b60469e8de31b62af2e47a`，与 test-156 Image 不同 |
| ACK 6.18 源码（只读） | WSL Ubuntu-24.04 `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a` | 本轮可打开，未改 |
| 4.19 QTI 驱动与配置 | WSL `/root/ms/src` @ `37303f0c5d83217c29a4bc0d8c689cd9e174af51` | `drivers/input/misc/qti-haptics.c`；`configs/out.config` 的 Windows 镜像在 `wt-review\host-work\board-reference\wsl-ms-patches\configs\out.config` |
| 原厂 DTBO 反编译 | `wt-review\host-work\board-reference\dtbo-dts\port-dtbo.*.dts` | 目录 README 写明 `port-dtbo.2.dts` 对应实机 `dtbo_idx=2`。**必须以 .2 为准**，不要误用 .0（参数不同，boost 在 .0 为 disabled） |
| 本轮临时解包（不入库） | `D:\capture\_offline-vibrator-unpack-20261202\` | 从 recovery ramdisk 取出 `payload/*`，用于独立哈希、抽 IKCONFIG、扫描 DTB 字符串。未写入本 git 目录 |

test-156 recovery 是 Android boot v2，外层 kernel 是 4.19 一阶段（`4.19.325-perf+-recovery-kexec`），ramdisk 里是二阶段载荷。本轮解包结果：

| 载荷 | 大小 | SHA-256（本轮计算，与 `payload/SHA256SUMS` 及 hardware-wifi 记录一致） |
|---|---|---|
| `payload/Image` | 49,399,816 | `1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1` |
| `payload/board.dtb` | 113,496 | `23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c` |
| `payload/initramfs.cpio.gz` | 4,328,987 | `78aab531036c01989a64df7849f2bdb19222210535d69887716b9008490b7371` |
| `payload/cmdline` | 694 | `27b6f899ce5b8585fd0db7e7991f14ece99ee84331460207df900908b1b438c6` |

IKCONFIG 提自 test-156 `payload/Image`（`IKCFG_ST` @ 23196752），`CONFIG_LOCALVERSION="-tb371fc-android16-firststage"`。与 hardware-wifi 记录的偏移一致。

二阶段 cmdline（`pre185-verify.txt` 与 `payload/cmdline` 一致，含 `mem=4608M`）：

```
console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 androidboot.verifiedbootstate=orange lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8 cpuidle.off=1 cpufreq.off=1 sysctl.kernel.panic_on_rcu_stall=1 tb371fc_dsi_delay_ms=180000 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 audit=0 sysctl.kernel.hardlockup_panic=1 sysctl.kernel.softlockup_panic=1 log_buf_len=4M mem=4608M
```

`kernel-kmsg.txt` 首行：`Linux version 6.18.65-tb371fc-android16-firststage (root@PC-20261110AJFF) ... clang version 22.0.2 ... #30 SMP PREEMPT Wed Dec  2 16:13:49 CST 2026`。

## 1. 原厂硬件证据（必须用 dtbo_idx=2）

来源：`host-work/board-reference/README.md` 写明 `port-dtbo.2.dts` 对应实机 `dtbo_idx=2`。节点摘录：

### 1.1 PM8150B SID 3：`qcom,haptics@c000`（`port-dtbo.2.dts` 约 766–845 行）

- `compatible = "qcom,haptics"`
- `reg = <0xc000 0x100>`
- `interrupt-names = "hap-sc-irq", "hap-play-irq"`
- `interrupts = <0x03 0xc0 0x00 0x03  0x03 0xc0 0x01 0x03>`（4-cell SPMI）
- `qcom,actuator-type = "lra"`
- `qcom,vmax-mv = <0x6a1>` = **1697 mV**
- `qcom,play-rate-us = <0x16fa>` = **5882 µs**（约 **170 Hz**）
- `qcom,lra-resonance-sig-shape = "sine"`
- `qcom,lra-auto-resonance-mode = "qwd"`
- `qcom,lra-allow-variable-play-rate`
- **`vdd-supply = <0x0e>`**，符号 `vreg_hap_boost`，指向下面的 boost 固定调节器
- 子节点 `wf_0`…`wf_5`：`qcom,effect-id` 0–5，波形 `0x3e`×8，同样的 vmax / play-rate，`lra-auto-resonance-disable`

父节点：`qcom,pm8150b@3`，`compatible = "qcom,spmi-pmic"`，`reg = <0x03 0x00>`。同一 SID 上还有 `qcom,pwms@b100`（`qcom,pwm-lpg`）和 `qcom,leds@d000`（`hr_led1/2`）。这些 PWM 属于指示灯，不是马达节点。

### 1.2 供电与使能脚（dtbo.2，与 dtbo.0 不同）

`regulator-haptics-boost`（约 1781–1791 行）：

- `compatible = "regulator-fixed"`
- `regulator-name = "vdd_hap_boost"`
- `gpio = <0x18 0x05 0x00>`：phandle `0x18` 是 `qcom,pm8150b@2/pinctrl@c000`（`#gpio-cells = <2>`），即 **PM8150B GPIO5**
- `pinctrl-0` 指向 `haptics_boost_default`：`pins = "gpio5"`，`function = "normal"`，`output-enable`，`drive-strength = 3`，`power-source = 1`
- `enable-active-high`，`startup-delay-us = 1000`
- **`status = "ok"`**（dtbo.0 里是 `disabled`，vmax 也是 `0xe10`=3600 mV。那是另一份 overlay，不能当实机配置）

结论：实机原厂 DT 把 LRA 的 VDD 接到由 PM8150B GPIO5 控制的 boost 调节器，并且该调节器是启用的。这是板级证据，不是从 pipa/elish 抄来的。

### 1.3 未见独立 haptic IC

在 14 份 `port-dtbo.*.dts` 中检索 `aw869` / `cs40l` / `drv26` / `gpio-vibrator` / `pwm-vibrator` / `qpnp-vibrator`：无独立芯片节点。触觉相关只有 `qcom,haptics`、`haptics_boost`、`vdd_hap_boost`。

供体 `vendor_build.prop` 有 `ro.vendor.config.lgsi.not_support_vibrator=true`（LGSI 认证类属性）。该属性**不能**单独证明“没有马达”，但也说明产品配置曾声明“不支持振动器”。见故障树。

## 2. 4.19 一阶段：驱动确实探测成功

`console-cdc.txt` 里的 `qcom,haptics` / `qti-haptics` 日志属于 **4.19.325-perf+-recovery-kexec**，不是 6.18。依据：同一份 console 在更早行打印 `Linux version 4.19.325-perf+-recovery-kexec`；6.18 的 `kernel-kmsg.txt` 全文检索无 `qcom,haptics` / `qti-haptics`。

典型顺序（第一次出现，约 1.46–2.17 s）：

```
qcom,haptics c440000.qcom,spmi:qcom,pm8150b@3:qcom,haptics@c000: parse device-tree failed, rc=-517
qcom,haptics ...: Linked as a consumer to regulator.80
input: qti-haptics as /devices/platform/soc/c440000.qcom,spmi/spmi-0/spmi0-03/c440000.qcom,spmi:qcom,pm8150b@3:qcom,haptics@c000/input/input6
```

`-517` 是 `EPROBE_DEFER`。4.19 驱动 `/root/ms/src/drivers/input/misc/qti-haptics.c` 在 `qti_haptics_probe()` 里对 `parse device-tree failed, rc=%d` 的打印与日志逐字相同；随后 `input_dev->name = "qti-haptics"`。`vdd-supply` 在 DT 解析阶段取 `vdd` 调节器，defer 后再成功并 `Linked as a consumer to regulator.80`，与 dtbo.2 的 `vdd-supply` 一致。

4.19 配置（`wsl-ms-patches/configs/out.config`）：

- `CONFIG_INPUT_QTI_HAPTICS=y`
- `# CONFIG_INPUT_PM8XXX_VIBRATOR is not set`
- `# CONFIG_LEDS_QPNP_VIBRATOR is not set` / `# CONFIG_LEDS_QPNP_VIBRATOR_LDO is not set`
- `# CONFIG_INPUT_DRV260X_HAPTICS is not set` 等

Kconfig：`depends on MFD_SPMI_PMIC`。compatible：`"qcom,haptics"`、`"qcom,pm660-haptics"`、`"qcom,pm8150b-haptics"`。用户接口是 **input FF**（`FF_CONSTANT`、`FF_GAIN`，以及可选 `FF_PERIODIC`/`FF_CUSTOM`），不是本文件观察到的 LED sysfs（本轮没有 4.19 的 sysfs 清单）。

源码引用：仓库本地树 `/root/ms/src`，SHA `37303f0c5d83217c29a4bc0d8c689cd9e174af51`，路径 `drivers/input/misc/qti-haptics.c`（2085 行），`MODULE_DESCRIPTION("QTI haptics driver")`。

## 3. 6.18 成功基线：节点和驱动都不在

### 3.1 `payload/board.dtb`

单颗 FDT，totalsize 113496，937 个节点，`model = Lenovo Xiaoxin Pad Pro 12.7 (TB371FC)`，`compatible = lenovo,tb371fc / qcom,sm8250`。

对本 DTB 做原始字节搜索：`haptic` / `vibra` / `qti-hap` / `pm8150b` / `vdd_hap` / `actuator-type` / `lra` 均为 0 次。存在的 PMIC 相关节点只有：

- `/soc@0/spmi@c440000`：`compatible = qcom,spmi-pmic-arb`
- `/soc@0/spmi@c440000/pmic@0`：`compatible = qcom,pm8150 / qcom,spmi-pmic`
- `/soc@0/spmi@c440000/pmic@0/pon@800`：`compatible = qcom,pm8998-pon`

也就是说，二阶段 DTB 是精简 firststage，只留了 PM8150 SID0 的 PON，没有把原厂 PM8150B SID2/3 和 haptics 合进来。

本轮在 ACK `arch/arm64` 下用脚本检索 `*tb371fc*` 未得到稳定的 dts 文件名（脚本曾被 CRLF 打断；与 hardware-wifi 一样，**不猜测**生成这份 113496 字节 DTB 的 `.dts` 路径）。补丁以可 include 的 dtsi 交付，由主执行端挂到实际 firststage DTS 上。

### 3.2 IKCONFIG 与源码

test-156 IKCONFIG 中与振动相关的符号：

- `CONFIG_INPUT=y`，`CONFIG_INPUT_FF_MEMLESS=y`
- `CONFIG_INPUT_PM8XXX_VIBRATOR=m`
- `# CONFIG_INPUT_REGULATOR_HAPTIC is not set`
- `# CONFIG_INPUT_DRV260X_HAPTICS` 等未打开
- **没有** `CONFIG_INPUT_QTI_HAPTICS`

已打开、移植时用得上的总线/电源基础设施：

- `CONFIG_SPMI=y`，`CONFIG_SPMI_MSM_PMIC_ARB=y`，`CONFIG_REGMAP_SPMI=y`
- `CONFIG_MFD_SPMI_PMIC=y`
- `CONFIG_PINCTRL_QCOM_SPMI_PMIC=y`
- `CONFIG_REGULATOR_FIXED_VOLTAGE=y`，`CONFIG_REGULATOR_QCOM_SPMI=y`

6.18 kmsg：`spmi_pmic_arb c440000.spmi: PMIC arbiter version v5 (0x50010000)`，之后没有 PM8150B haptics 探测。input 只有 `NVTCapacitiveTouchScreen`（input0，后来 input1）。

ACK 6.18.65 `drivers/input/misc/` 现有 vibrator/haptic 文件是上游通用驱动（`pm8xxx-vibrator.c`、`gpio-vibra.c`、`pwm-vibra.c`、`cs40l50-vibra.c` 等），**没有** `qti-haptics.c` / `qpnp-haptics.c`。对 `qcom,haptics` 的 `*.c` 检索为空。Kconfig 无 `INPUT_QTI_HAPTICS`。

initramfs：hardware-wifi 已列出只有 `panel-novatek-nt36523.ko`、`sdhci-msm.ko`、`nt36523_ts.ko`、`tb371fc-ktz8866.ko`。本轮未再解包 initramfs 重复计数，采用该记录。其中没有 haptics 模块。

`CONFIG_INPUT_PM8XXX_VIBRATOR=m` **不能**绑定 `compatible = "qcom,haptics"`，且模块也没进 initramfs。不要把它当成已经启用的方案。

## 4. Android HAL / VINTF（服务起来 ≠ 已经振动）

来源：test-156 `kernel-kmsg.txt`、`android-logcat.txt`；对照 test-079 取证与 `host-work/evidence-json/init-hal-comparison.json`、`vendor_build.prop`。

| 项 | 观察 |
|---|---|
| init rc | `init: Parsing file /vendor/etc/init/vendor.qti.hardware.vibrator.service.rc` |
| 服务 | `starting service 'vendor.qti.vibrator' ... pid 871` |
| VINTF | 设备清单有 `android.hardware.vibrator.IVibrator/default`。system_server 找不到 `IVibratorManager/default`（“No alternative instances declared in VINTF”）。framework 清单有 `android.frameworks.vibrator.IVibratorControlService/default` |
| 进程 SELinux 上下文 | `u:r:hal_vibrator_default:s0`（selinux=permissive） |
| 能力 | `QTI Vibrator reporting capabilities: 1`，随后 `QTI Vibrator off`。与 AIDL `Capability.ON_CALLBACK = 1<<0` 相符；SystemUI `LongPressHapticBuilder: The LOW_TICK and/or SPIN primitives are not supported` 与“只有 on、没有 compose primitive”一致 |
| 框架 | `VibratorManagerService` 在 boot phase 500 初始化 |

test-156 桌面交互期间（约 07:58:36–07:59:35，与 Taskbar 返回键 / Glimpse 等 UI 同时），HAL 日志共计：

- `Vibrator perform effect 0` × 6，每次 `Vibrator on for timeoutMs: 20`，约 20 ms 后 `Notifying on complete` + `QTI Vibrator off`
- `Vibrator perform effect 5` × 2，`timeoutMs: 30`，同样 complete

**这些日志只能证明 HAL 走到了 on/off 完成回调，不能证明内核写入了 PM8150B haptics 寄存器，更不能证明马达物理运动。** 20–30 ms 也短到难以作为人工“感觉到了”的证据。6.18 kmsg 同期没有 haptics 驱动打印。本轮日志里也没有 HAL 打开 `/dev/input/event*` 或某个 sysfs 失败/成功的路径记录，需要补采。

`ro.vendor.config.lgsi.not_support_vibrator=true` 出现在供体 `vendor_build.prop` 和 test-079 的 `getprop` 中。test-156 日志未直接 dump 该属性，但 vendor 分区若沿用供体则很可能仍在。即便如此，test-156 上 vibrator 服务仍启动并 perform effect，说明这条属性**至少没有**把 AIDL 服务关掉。它会不会影响设置项或其它上层策略，本轮没有 dumpsys 证据。

test-079 的 `vibrator.default.so` 与 `vendor.qti.hardware.vibrator.service` 只能说明 LOS23 用户态组件存在，不能外推到 6.18 内核路径已经打通。

## 5. 上游与原厂对照（注明出处）

| 对象 | 仓库/树 | SHA | 路径 | 说明 |
|---|---|---|---|---|
| 原厂 DTBO（实机 idx=2） | 本地反编译，索引见 `host-work/board-reference/README.md` | 工作树 `8f48f0aa...` | `host-work/board-reference/dtbo-dts/port-dtbo.2.dts` | LRA + boost 启用 + vdd-supply |
| 4.19 QTI 驱动 | WSL `/root/ms/src`（R108 衍生，目录 README 称为 wsl-ms 工作树） | `37303f0c5d83217c29a4bc0d8c689cd9e174af51` | `drivers/input/misc/qti-haptics.c`，Kconfig `INPUT_QTI_HAPTICS` | compatible 含 `qcom,haptics` / `qcom,pm8150b-haptics` |
| 4.19 配置 | 同上，Windows 镜像 | 同树导出 | `host-work/board-reference/wsl-ms-patches/configs/out.config` | `CONFIG_INPUT_QTI_HAPTICS=y` |
| ACK 6.18.65 | `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a` | 目录名中的 `c22205f6...` 为该 common 快照 | `drivers/input/misc/`、`drivers/input/misc/Kconfig` | 无 QTI haptics 驱动 |
| test-156 内核/DT | 上述 payload | Image/dtb SHA 见第 0 节 | IKCONFIG；`board.dtb` | 无符号、无节点 |
| 其它骁龙 870 机 | — | — | — | **未引用、未抄 GPIO/供电/时钟** |

## 6. 故障树（支持 / 反证）

见 `ROOT-CAUSE.md`。离线最高 E3。不自称根因已证实，不标 E4/E5。

## 7. 日志引用时的易错点（已独立纠正）

1. 不要把 `console-cdc.txt` 里 1–2 秒的 `qti-haptics` 探测写成 6.18 的成功。那是 4.19 一阶段。
2. 不要用 `port-dtbo.0.dts` 的 vmax=3600 mV、boost=`disabled` 当实机配置。
3. 不要把 `CONFIG_INPUT_PM8XXX_VIBRATOR=m` 或 “vendor.qti.vibrator running” 写成马达已工作。
4. 不要把 HAL 的 20 ms `Notifying on complete` 写成物理振动已验证。

## 8. 本轮离线验证做了什么、没做什么

已做：

- 当场核对两棵树 HEAD、test-156 recovery/Image/dtb SHA（独立解包哈希）
- 原厂 dtbo.2 全文核对节点、供电、GPIO
- 4.19 日志与 `qti-haptics.c` 打印字符串交叉核对
- 扫描 test-156 `board.dtb` 字节与 IKCONFIG 符号
- 只读打开 ACK 6.18 源码树，确认无该驱动
- 只读检索 test-156 kmsg/logcat/console（未把整份日志复制进盒子或本目录）
- 用 WSL `dtc` 1.7.0 对 `PATCHSET/tb371fc-pm8150b-haptics.dtsi` 的包装测试 dts 做语法编译（见 PATCHSET/README.md）

未做（必须写明）：

- **没有交叉编译通过**：未编 6.18 Image、未编 `qti-haptics.o`、未跑 modpost、未核对 vermagic
- 未跑 `dtbs_check`（没有把片段挂进完整 firststage dts 工程）
- 未对 VINTF XML 做主机侧 `vintf` 工具验证（只有运行时 servicemanager 日志）
- 未在真机执行 `VERIFY.sh`，没有人工振动确认，没有电流采集
- 未 strace / 列出 `vendor.qti.vibrator` 打开的 fd
- 未改、未刷、未 commit、未 push
''')
print("EVIDENCE done")
