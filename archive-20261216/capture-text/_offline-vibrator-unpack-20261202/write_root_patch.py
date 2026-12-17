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

w("ROOT-CAUSE.md", r'''# 故障树与假设（振动器）

时间：2026-12-02 18:04（Asia/Shanghai，UTC+8）。  
离线盘点不得自称根因已证实，不得标 E4/E5。下面每一条都标了支持、反证和证据等级。

现象（已核实）：在 test-156 成功桌面基线上，Android `vendor.qti.vibrator` 已运行，并能在 UI 反馈路径发出短促 `IVibrator.on`；与此同时，6.18 内核日志和二阶段 DTB 都看不到 PM8150B haptics 设备。一阶段 4.19 则能注册 `qti-haptics`。是否有可感知的物理振动，尚无合格观测。

## H1（主假设，E3）：6.18 firststage 未合入 PM8150B haptics 节点，且未移植 `qti-haptics` 驱动，所以内核没有接管马达

支持：

- test-156 `board.dtb` 字节级没有 `haptic` / `pm8150b` / `vdd_hap`；SPMI 子节点只到 `pmic@0/pon@800`
- 6.18 kmsg 有 `spmi_pmic_arb`，无 `qcom,haptics` / `qti-haptics`；input 只有触控
- test-156 IKCONFIG 无 `CONFIG_INPUT_QTI_HAPTICS`；ACK 6.18.65 源码无该驱动
- 原厂 dtbo.2 与 4.19（`CONFIG_INPUT_QTI_HAPTICS=y`）形成清楚对照：同样的 `qcom,pm8150b@3:qcom,haptics@c000` 在 4.19 上 defer 之后探测成功

反证 / 边界：

- 还不能证明“只要补上 DT + 驱动，马达就一定能抖”。那一步需要真机验收（物理运动）
- HAL 在没有 6.18 haptics 驱动日志的情况下仍打印 `Notifying on complete`，说明用户态完成回调不是内核成功的充分条件，但也不自动推翻 H1

证据等级：**E3**（源码、DTB、两份内核日志互相独立核对）。这是当前最强、且足以指导下一步最小补丁方向的假设。**不是已证实的根因。**

## H2（E1–E2）：物理 LRA 未焊接，或 boost/供电在硬件上未连通，即使内核打通也不会抖

支持：

- 供体 `ro.vendor.config.lgsi.not_support_vibrator=true`（产品配置曾声明不支持振动器）
- 本轮没有任何人工“平板确实短振一下”的记录，也没有电流或示波器数据
- PMIC 外设可以在没有负载的情况下成功 probe（4.19 注册 input 设备 ≠ 机械振动）

反证：

- 实机 dtbo.2 **启用**了 `vdd_hap_boost`，并把 `vdd-supply` 接到 haptics 节点；还写了 1697 mV / 170 Hz 的 LRA 参数和 6 条波形。这更像为真实 LRA 准备的板级描述，而不是一份未改的参考 dtsi 残留（对比 dtbo.0 才是 boost disabled + 3600 mV）
- 4.19 不仅 parse 了节点，还 link 到了 boost 调节器

结论：H2 不能排除，也还压不过 dtbo.2 的板级描述。必须用一次可感知振动或供电电流来判别。等级最多 **E2**（属性是软证据），机械事实仍是 **E0/E1**。

## H3（E1）：HAL 与内核接口不匹配（例如 HAL 写 LED sysfs，而驱动只提供 input FF）

支持：

- 4.19 驱动注册的是 `EV_FF` input 设备 `qti-haptics`，不是本轮在日志里看到的 LED 类节点
- 本轮没有 HAL 打开的 fd / sysfs 路径

反证：

- QTI AIDL 服务与 QTI 内核驱动是同一厂商 pairing，4.19 上这条组合是原厂默认；更可能在 6.18 上因为节点/驱动缺失而“空转完成”，而不是接口天生接错
- 需要补采后再升格

等级：**E1**。即便 H3 成立，也只有在 H1 修复之后才成为主矛盾。

## H4（基本排除到 E3 反证）：`lgsi.not_support_vibrator` 或其它属性把振动关掉了

反证：test-156 上 `vendor.qti.vibrator` 已启动，并对 UI 事件执行 `perform effect` / `on`。该属性没有阻止服务和 on 路径。它最多影响设置菜单或其它策略，不是“服务没起来”的原因。

## H5（基本排除）：当前诊断 cmdline / 测试脚本把振动外设关掉了

检索 test-156 cmdline 与 kdiag/autoconfig 日志，没有 `vib`/`haptic` 相关参数，也没有脚本卸载 haptics。`cpuidle.off=1` / `cpufreq.off=1` / `mem=4608M` 与“DT 里没有这个设备”不是同一类问题。禁止为了测振动而去掉 `mem=4608M`。

## H6（E0，信息缺口）：kexec 之后 PMIC/SPMI 电源状态残留，导致即使补了节点也玩不了 haptics

尚未采集 6.18 上 PM8150B 外设寄存器或 boost GPIO 电平。只有在 H1 的 DT+驱动合入后，若 probe 失败或 on 无电流，再查这一条。现在不能当主因。

## 当前建议的解释（不是结论）

优先按 H1 做最小、可回退的内核侧修复：把 dtbo.2 的最小节点合入 firststage DTB，并移植 4.19 的 `qti-haptics` 驱动。验收必须包含人工可感知振动（或明确记录“指令成功但人感觉不到”），再用这个结果接受或拒绝 H2。不要先重写 HAL。
''')

DTSI = r'''// SPDX-License-Identifier: GPL-2.0-only
/*
 * TB371FC PM8150B haptics fragment, extracted from the device's own
 * factory DTBO overlay index 2.
 *
 * Source (do not substitute another SM8250 board):
 *   wt-review/host-work/board-reference/dtbo-dts/port-dtbo.2.dts
 *   (board-reference/README.md: port-dtbo.2.dts == runtime dtbo_idx=2)
 * Working tree: review/offline-round1 @ 8f48f0aa52045b3bf647cfa6a80cf779d55e0e05
 *
 * Values (decimal):
 *   vmax-mv = 1697 (0x6a1)
 *   play-rate-us = 5882 (0x16fa)  ~170 Hz LRA
 *   boost GPIO = PM8150B GPIO5, active-high, status okay
 *
 * This file is a candidate include for the firststage DTS that produces
 * test-156 payload/board.dtb. The exact .dts filename was not identified
 * this round; do not guess it. Hook it under the existing
 * spmi@c440000 node as siblings of pmic@0.
 *
 * Status: static dtc syntax check only. Not compiled into an Image.
 * Not device-tested.
 */

/* Fixed boost regulator. GPIO phandle must be SID2 pinctrl (pm8150b_gpios). */
vdd_hap_boost: regulator-haptics-boost {
	compatible = "regulator-fixed";
	regulator-name = "vdd_hap_boost";
	gpio = <&pm8150b_gpios 5 0>;
	pinctrl-names = "default";
	pinctrl-0 = <&haptics_boost_default>;
	startup-delay-us = <1000>;
	enable-active-high;
	status = "okay";
};

/*
 * Append these two SPMI slaves under the existing spmi@c440000.
 * Do not copy charger/fg/adc trees from other boards.
 */
&spmi_bus {
	pmic@2 {
		compatible = "qcom,pm8150b", "qcom,spmi-pmic";
		reg = <0x2 0x0>;
		#address-cells = <2>;
		#size-cells = <0>;

		pm8150b_gpios: pinctrl@c000 {
			compatible = "qcom,pm8150b-gpio", "qcom,spmi-gpio";
			reg = <0xc000 0xc00>;
			gpio-controller;
			#gpio-cells = <2>;
			/* Disallowed pins taken from factory dtbo.2: 3, 4, 11 */
			gpio-reserved-ranges = <3 2>, <11 1>;

			haptics_boost_default: haptics-boost-default-state {
				pins = "gpio5";
				function = "normal";
				output-enable;
				input-disable;
				bias-disable;
				power-source = <1>;
				/* qcom,drive-strength = <3> in factory overlay;
				 * 6.18 pinctrl binding may use drive-strength.
				 * Keep factory meaning: drive-strength 3.
				 */
				drive-strength = <3>;
			};
		};
	};

	pmic@3 {
		compatible = "qcom,pm8150b", "qcom,spmi-pmic";
		reg = <0x3 0x0>;
		#address-cells = <2>;
		#size-cells = <0>;

		haptics@c000 {
			compatible = "qcom,pm8150b-haptics", "qcom,haptics";
			reg = <0xc000 0x100>;
			interrupts = <0x3 0xc0 0x00 0x03>, <0x3 0xc0 0x01 0x03>;
			interrupt-names = "hap-sc-irq", "hap-play-irq";
			qcom,actuator-type = "lra";
			qcom,vmax-mv = <1697>;
			qcom,play-rate-us = <5882>;
			qcom,lra-resonance-sig-shape = "sine";
			qcom,lra-auto-resonance-mode = "qwd";
			qcom,lra-allow-variable-play-rate;
			vdd-supply = <&vdd_hap_boost>;

			wf_0 {
				qcom,effect-id = <0>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
			wf_1 {
				qcom,effect-id = <1>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
			wf_2 {
				qcom,effect-id = <2>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
			wf_3 {
				qcom,effect-id = <3>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
			wf_4 {
				qcom,effect-id = <4>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
			wf_5 {
				qcom,effect-id = <5>;
				qcom,wf-vmax-mv = <1697>;
				qcom,wf-pattern = /bits/ 8 <0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e 0x3e>;
				qcom,wf-play-rate-us = <5882>;
				qcom,wf-brake-pattern = /bits/ 8 <0x00>;
				qcom,wf-repeat-count = <1>;
				qcom,wf-s-repeat-count = <1>;
				qcom,lra-auto-resonance-disable;
			};
		};
	};
};
'''
w("PATCHSET/tb371fc-pm8150b-haptics.dtsi", DTSI)
print("dtsi+root done")
