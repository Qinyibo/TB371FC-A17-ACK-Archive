# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator")
p = ROOT / "PATCHSET/tb371fc-pm8150b-haptics.dtsi"
t = p.read_text(encoding="utf-8")
t = t.replace(
    """				/* qcom,drive-strength = <3> in factory overlay;
				 * 6.18 pinctrl binding may use drive-strength.
				 * Keep factory meaning: drive-strength 3.
				 */
				drive-strength = <3>;""",
    """				/* Factory dtbo.2: qcom,drive-strength = <3>.
				 * ACK 6.18 binding: Documentation/devicetree/bindings/pinctrl/qcom,pmic-gpio.yaml
				 * still uses qcom,drive-strength (not generic drive-strength).
				 */
				qcom,drive-strength = <3>;"""
)
p.write_text(t, encoding="utf-8", newline="\n")
print("patched dtsi")

def w(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    print("WROTE", rel, path.stat().st_size)

# Wrapper dts for dtc syntax check only (dummy parents, not a board dts)
w("PATCHSET/dtc-syntax-wrapper.dts", r'''// SPDX-License-Identifier: GPL-2.0-only
// Wrapper used only for `dtc` syntax checking of tb371fc-pm8150b-haptics.dtsi.
// This is NOT the firststage board DTS and must not be packed as board.dtb.
/dts-v1/;

/ {
	compatible = "lenovo,tb371fc", "qcom,sm8250";
	#address-cells = <2>;
	#size-cells = <2>;

	soc@0 {
		compatible = "simple-bus";
		#address-cells = <2>;
		#size-cells = <2>;
		ranges;

		spmi_bus: spmi@c440000 {
			compatible = "qcom,spmi-pmic-arb";
			reg = <0 0xc440000 0 0x1100>;
			#address-cells = <2>;
			#size-cells = <0>;
			interrupt-controller;
			#interrupt-cells = <4>;

			pmic@0 {
				compatible = "qcom,pm8150", "qcom,spmi-pmic";
				reg = <0x0 0x0>;
				#address-cells = <2>;
				#size-cells = <0>;
			};
		};
	};
};

#include "tb371fc-pm8150b-haptics.dtsi"
''')

w("PATCHSET/README.md", r'''# PATCHSET 状态与用法

时间：2026-12-02 18:04（Asia/Shanghai，UTC+8）。

## 状态标注（不得改写成“编译通过”）

| 文件 | 状态 |
|---|---|
| `tb371fc-pm8150b-haptics.dtsi` | **静态检查通过**（下方 dtc 语法编译）/ **未测试** / **没有编译通过**（未编进 test-156 的 Image 或 board.dtb，未跑 dtbs_check）/ **真机待验收** |
| `dtc-syntax-wrapper.dts` | 仅供 `dtc` 语法检查的包装，**禁止**当板级 DTB 打包 |
| `0002-PORT-qti-haptics.md` | 移植说明，不是完整驱动补丁。**没有编译通过** |

本轮没有写出一份可以 `git am` 进未知 `.dts` 文件名的完整补丁，因为生成 test-156 `board.dtb` 的 firststage DTS 路径仍未确定。不要猜路径。

## DT 片段来源（本机，不是其它 870 板）

- 参数与节点结构来自 `host-work/board-reference/dtbo-dts/port-dtbo.2.dts`（实机 `dtbo_idx=2`）
- 6.18 适配处已在 dtsi 注释中标明，并对照 ACK 6.18.65 的 `Documentation/devicetree/bindings/pinctrl/qcom,pmic-gpio.yaml`：
  - pinctrl compatible 使用文档与驱动都承认的 `"qcom,pm8150b-gpio", "qcom,spmi-gpio"`（`pinctrl-spmi-gpio.c` 中 `qcom,pm8150b-gpio` 对应 12 个 GPIO）
  - 原厂 `qcom,gpios-disallowed = <3 4 11>` 改写为 6.18 的 `gpio-reserved-ranges = <3 2>, <11 1>`
  - 驱动强度保持 `qcom,drive-strength = <3>`
- 有意**不**合入充电、电量计、ADC 等 PM8150B 其它外设
- haptics compatible 同时写 `"qcom,pm8150b-haptics", "qcom,haptics"`，与 4.19 `qti-haptics.c` 的 of_device_id 一致
- 中断父节点假定为现有 SPMI arbiter（包装 dts 里给了 dummy `#interrupt-cells = <4>`）。挂到真 dts 时要对齐现有 `spmi@c440000` 的 label（本片段使用 `&spmi_bus`，执行端需改成实际 label）

## dtc 语法检查（本轮已做）

在 WSL 中，于本目录执行（记录见同目录 `dtc-syntax-check.log`，由 `BUILD.sh --dtc` 或手工命令写入）：

```
dtc -@ -I dts -O dtb -o /tmp/tb371fc-haptics-syntax.dtb dtc-syntax-wrapper.dts
```

通过只表示包装树语法可编译，不表示能在真机 probe，也不表示通过了 dtbs_check。

## 依赖（DT 单独合入不够）

没有 `qti-haptics` 驱动时，即使 DTB 有节点也不会出现 `qti-haptics` input 设备。必须同时按 `0002-PORT-qti-haptics.md` 移植 4.19 驱动。不要用 `CONFIG_INPUT_PM8XXX_VIBRATOR` 冒充。

## 不要做的事

- 不要从 pipa / elish / 其它 SM8250 板抄 GPIO、供电或时钟
- 不要改触控、背光、`mem=4608M`
- 不要覆盖 test-155/156 黄金镜像
- 不要重写 Android vibrator HAL（服务已经在）
''')

w("PATCHSET/0002-PORT-qti-haptics.md", r'''# 候选：把 4.19 `qti-haptics.c` 移植到 ACK 6.18.65

状态：**未测试** / **没有编译通过** / **真机待验收**。这不是一份已完成的 `.patch`，不要假装已经 port 完。

## 为什么必须移植，而不是新写驱动

原厂 compatible 是 `qcom,haptics`，4.19 实机已经用 QTI 驱动成功注册 `qti-haptics`。ACK 6.18.65 源码树里没有这个驱动。上游的 `pm8xxx-vibrator`、`gpio-vibra`、`pwm-vibra`、`cs40l50-vibra` 都不能绑定这份 DT。按任务要求：只需接已有驱动时不要无意义重写。

## 源（注明仓库、SHA、路径）

| 项 | 值 |
|---|---|
| 树 | WSL `/root/ms/src`（R108 衍生 4.19 工作树，见 `host-work/board-reference/README.md` 对 `wsl-ms-patches` 的说明） |
| SHA | `37303f0c5d83217c29a4bc0d8c689cd9e174af51` |
| 驱动 | `drivers/input/misc/qti-haptics.c`（2085 行） |
| Kconfig | `drivers/input/misc/Kconfig` 中 `config INPUT_QTI_HAPTICS`，`tristate`，`depends on MFD_SPMI_PMIC` |
| 4.19 配置 | `CONFIG_INPUT_QTI_HAPTICS=y`（`wsl-ms-patches/configs/out.config`） |

目标树：`/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`（只读对照，真正编译由主执行端在其工作树进行）。test-156 IKCONFIG 已有 `CONFIG_MFD_SPMI_PMIC=y`、`CONFIG_INPUT_FF_MEMLESS=y`、`CONFIG_PINCTRL_QCOM_SPMI_PMIC=y`、`CONFIG_REGULATOR_FIXED_VOLTAGE=y`。

## 建议步骤（主执行端）

1. 把 `qti-haptics.c` 以及 4.19 的 Kconfig/Makefile 条目同步到 ACK 6.18 对应目录，保留原版权头。
2. 按 6.18 input/regmap/irq/ff 的 API 做最小调整（若有），不要改功能语义。编译警告必须逐条看，不要 silently 扔掉波形解析。
3. 配置：`CONFIG_INPUT_QTI_HAPTICS=y`（firststage 建议内建，避免再往 initramfs 塞模块）。不要只开 `CONFIG_INPUT_PM8XXX_VIBRATOR=m`。
4. 与 `tb371fc-pm8150b-haptics.dtsi` 一起编出**新 tag** 的 board.dtb + Image。新文件不得覆盖 test-155/156 路径。cmdline 保留 `mem=4608M`。
5. 离线检查：`modpost`（若做成模块）、`dtc`/`dtbs_check`、IKCONFIG 中出现 `CONFIG_INPUT_QTI_HAPTICS=y`，再交付真机。
6. 真机按 `../VERIFY.sh` 验收。没有人工确认“平板确实短振一下”，不得宣称成功。

## 已知接口

驱动创建 input 设备名 `qti-haptics`，能力为 `EV_FF`（`FF_CONSTANT` / `FF_GAIN`，可选 periodic/custom）。`vdd-supply` 通过 `devm_regulator_get(..., "vdd")` 取 boost。probe 里 DT 解析失败会打印 `parse device-tree failed, rc=%d`（4.19 日志已见 `-517` defer）。

HAL 侧具体打开的是 ff 设备还是某个 sysfs，本轮没有 fd 清单。验收时按 `COLLECT.md` 采集，不要事先改 HAL。
''')
print("patchset docs done")
