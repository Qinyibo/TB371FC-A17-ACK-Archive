# 02 · 带电 Type-C 扩展坞反复协商，HDMI 无信号

请独立审查这个问题。设备为联想小新 Pad Pro 12.7 2023（TB371FC / spinel，骁龙 870 SM8250-AC，Adreno 650），AOSP 17 QPR2 + ACK 6.18.65，UFS 直启。当前实机组合为实验内核 SS03 和原生 Vendor UG01。以下材料来自本机 2026-12-15 的采集及对应源码。你没有设备或仓库访问权，直接依据文中材料和公开上游源码交叉排查，缺证请标明。

请按“最可能原因与证据 → 最强反例 → 下一次只改一个变量的实机实验 → 何种结果推翻判断 → 最小源码改动与回退”回答。请优先给能区分假设的实验，列可核实的源码文件、函数和上游链接。不要把未知硬件行为讲成定论。测试时保护用户数据、调试通道和既有功能。禁用常驻保活、盲重试、固定延时、吞错、全局降性能、私有兼容桥和修改上游 Android framework。只做分析，不执行设备操作。

## 核心问题

实机 Type-C 扩展坞接 HDMI 显示器无信号。请拆开供电角色、数据角色、DP Alt Mode、AUX 和 KMS，给出最短的诊断路径。不能直接假设插上外接电源就完成了数据协商。

- 无外供时无 Type-C partner，方向 unknown，UDC 仍显示 configured/high-speed，存在前一条链路状态残留。
- 扩展坞接电后正反方向都识别到 partner，PD 合约 12 V/1.58 A，采样电压约 11.79/11.82 V。合约值不能代表实测输入功率。平板仍是 sink/device。对端 SVID ff01，VDO 0x00000c05，active=no；另有 057e。离线本地 DP VDO 0x1c46，与该对端的候选通道交集为 C/D，请独立核对方向语义。
- normal 方向两个独立 TCPM 窗口分别有 6 和 13 个完整循环，起点间隔中位数 671.434、670.635 ms。对端请求 DR_SWAP，本端 NOT_SUPPORTED，对端再回 NOT_SUPPORTED，本端 SOFT_RESET，随后重新建立 PD 合约。反插只验到能力和合约，未声明两方向都有完整循环计数。

```text
[11687.022135] PD RX, header: 0x9a9 [1]
[11687.022143] PD TX, header: 0x490
[11687.023450] PD TX complete, status: 0
[11687.024661] PD RX, header: 0xbb0 [1]
[11687.024667] state change SNK_READY -> SNK_SOFT_RESET [rev3 NONE_AMS]
[11687.024679] state change SNK_SOFT_RESET -> AMS_START [rev3 SOFT_RESET_AMS]
[11687.024685] state change AMS_START -> SOFT_RESET_SEND [rev3 SOFT_RESET_AMS]
[11687.024909] PD TX, header: 0x8d
[11687.026133] PD TX complete, status: 0
```

**drivers/usb/typec/tcpm/tcpm.c**

```c
// L3986–4006
	case PD_CTRL_DR_SWAP:
		/*
		 * XXX
		 * 6.3.9: If an alternate mode is active, a request to swap
		 * alternate modes shall trigger a port reset.
		 */
		if (port->typec_caps.data != TYPEC_PORT_DRD) {
			tcpm_pd_handle_msg(port,
					   port->negotiated_rev < PD_REV30 ?
					   PD_MSG_CTRL_REJECT :
					   PD_MSG_CTRL_NOT_SUPP,
					   NONE_AMS);
		} else {
			if (port->send_discover && port->negotiated_rev < PD_REV30) {
				tcpm_queue_message(port, PD_MSG_CTRL_WAIT);
				break;
			}

			tcpm_pd_handle_state(port, DR_SWAP_ACCEPT, DATA_ROLE_SWAP, 0);
		}
		break;
```

**板级 AIDL UsbPort.cpp 当前在机版，关键限制**

```cpp
// L32–50
bool snapshot(PortStatus& port) {
    const string root = kPath;
    string data, power, type;
    if (!readLine(root + "/data_role", data) || !readLine(root + "/power_role", power) ||
        !readLine(root + "/port_type", type)) return false;
    if (data != "[device]" || power != "[sink]" || type != "[sink]") {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "Unexpected kernel roles %s %s %s",
                            data.c_str(), power.c_str(), type.c_str());
        return false;
    }
    port.portName = kPort;
    port.supportedModes = {PortMode::UFP};
    port.usbDataStatus = {UsbDataStatus::UNKNOWN};
    // Read attributes observed on the port before deciding whether the
    // partner is still present. A removal has its own typec uevent.
    string orientation, udc;
    if (!readLine(root + "/orientation", orientation) ||
        !readLine("/sys/class/udc/a600000.usb/state", udc)) return false;
    struct stat st;
// L61–67
    port.currentPowerRole = PortPowerRole::SINK;
    port.currentMode = PortMode::UFP;
    port.currentDataRole = PortDataRole::DEVICE;
    if (udc == "configured" || udc == "addressed" || udc == "suspended") {
        port.usbDataStatus = {UsbDataStatus::ENABLED};
    }
    port.powerBrickStatus = PowerBrickStatus::UNKNOWN;
// L130–136
        if (name == kPort) {
            info.portName = name;
            info.sysfsPath = kPath;
            info.connectorType = ConnectorType::C;
            info.powerRolesSupported = {PortPowerRole::SINK};
            info.dataRolesSupported = {PortDataRole::DEVICE};
            status = Status::SUCCESS;
```

## 硬件链路及未上机候选

原厂 R108 同机运行 DTB 的 DP AUX 指向 I²C19 FSA4480@42，另有 PS5169@28。SS03 已有 QMP 与 PS5169，现机 I²C19 和 MDSS DP 关闭，未声明本机 DP Alt Mode，未交付 fsa4480.ko 和 typec_displayport.ko。PS5169 电源声明缺失，尚未确认正确电源，不要猜测。协作者已有驱动绑定记录，当前 ROM 尚未验外屏。

下面是只改变数据角色的离线候选，第一项 sink PDO 原值 0x0401912c。保持受电、不新增源 PDO、不允许供电角色切换。后续独立候选才会接通 SBU 和 DP 图。

```dts
// SPDX-License-Identifier: GPL-2.0-only
// Powered dock: allow a data-role swap without offering VBUS.
// SS03 sink PDO 1 gains PDO_FIXED_DATA_SWAP only. Keep the other PDOs.
&{/soc@0/spmi@c440000/pmic@2/typec@1500/connector} {
	data-role = "dual";
	sink-pdos = <0x0601912c 0x0002d12c 0x0003c0fa 0xc0dc213c>;
};

&{/soc@0/usb@a6f8800/usb@a600000} {
	dr_mode = "otg";
	usb-role-switch;
	role-switch-default-mode = "peripheral";
};
```

## 需要独立核对

1. 只允许 sink + 双数据角色，能否在该坞上进入 DFP 并继续 DP Discover Modes？哪些前置条件或 TCPM 行为会拒绝？解释第二个 NOT_SUPPORTED 与软复位。不能把这一步通过等同于 HDMI 已修好。
2. 审查 DWC3 的 host 切换是否会意外供 VBUS，如何确保受电约束有效？Android AIDL 如何正确报告数据角色、供电角色和模式，并避免把旧 UDC 的 configured 当作主机就绪？
3. 给出分阶段检查顺序，覆盖 SVID、Enter/Configure、FSA4480、PS5169、QMP、HPD、AUX、EDID、DRM atomic 和拔坞后 USB 联机恢复。请给出出现哪条日志才进入下一步。不要照搬下游 PHY 寄存器偏移。
