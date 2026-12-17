# #02 视频与坞内 USB Hub 共存 · 离线证据与源码审计

- 时间：2026-12-16（OpenCode-1216-A，接班号 72）
- 类型：纯离线证据/源码核对；未操作设备、未带坞、未插拔、未刷写、未改产品树或 Git。
- 证据：`D:/capture/TB371FC-20261216-Gemini-Review/topics/C-Dock-DP-QMP.md`、`TB371FC-Gemini-Review-44.md`；`D:/capture/TB371FC-20261215-P0/USB3/DockRole01/`、`DockWR02/`；`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/DockLive/after-connect.txt`、`dock-detail.txt`、`before.txt`；源码 `drivers/usb/typec/mux/fsa4480.c`、`ps5169.c`、`drivers/phy/qualcomm/phy-qcom-qmp-combo.c`、`drivers/usb/dwc3/{core.c,drd.c,gadget.c}`、`drivers/usb/typec/tcpm/tcpm.c`。

## 1. 既有现场证据核对

### 对照组合
- **角色包 / DR01（未启用 DP）**：`DR_SWAP_ACCEPT → DR_SWAP_CHANGE_DR → SNK_READY` 后 `host + sink`、本机 VBUS disabled、0 users；两个下游 Hub 存在，协商 480 与 10000 Mb/s（`C-Dock-DP-QMP.md` 同机三组对照表）。
- **DP / UG03（启用 DP Alt Mode）**：正反两方向均进入 Type-C DP state D、HBR2×2，实际显示 2560×1440@60，HPD=1、EDID 256 B，`card0-DP-1` connected/enabled；但只看到根 Hub，未见坞内下游 Hub。正插回电脑可自动恢复；反插回电脑需一次标准 Gadget 重置（历史记录）。
- `DockLive/after-connect.txt`（uptime 13661.49 s，同一异常/接坞窗口）：
  - `/sys/class/typec/port0/data_role=[host] device`、`power_role=[sink]`；partner `type=ama`、`supports_usb_power_delivery=yes`；
  - `card0-DP-1/status=connected`、`enabled=enabled`，`HDMI 屏幕` 2560×1440@59.96793；
  - `/sys/bus/usb/devices` 仅 `1-0:1.0 2-0:1.0 usb1 usb2`（只有两个根 Hub，没有 1-1/2-1 下游 Hub）；
  - 末尾 dmesg 可见 `dwc3 a600000.usb: request ... was not queued to ep0out` 后 xHCI 注册 `usb1` 的记录；需与早先角色切换时序分开看，不能单凭该尾部日志定因。
- `C-Dock-DP-QMP.md` 的 DP/UG03 端口快照：`usb1-port1/state` 与 `usb2-port1/state` 均 `not attached`、`over_current_count=0`；`port01 0x000206e1 Powered Connected Disabled Link:Polling PortSpeed:1 Change: CSC`，`port02 0x000002a0 Powered Not-connected Disabled Link:RxDetect PortSpeed:0`。即 **USB2 根端口出现连接状态变化（CSC）但没有完成有效枚举，USB3 根端口未连接**；没有过流计数。注意快照是某一时刻，不能替代 DP Configure 前后连续 PORTSC/IRQ 轨迹。

### 时间锚点（已有同次启动记录，来自 `C-Dock-DP-QMP.md`）
- 612.374/612.650 s：RX VDM、`SNK_READY -> DR_SWAP_ACCEPT`；612.666 s：`DR_SWAP_CHANGE_DR -> SNK_READY`；612.695 s：`qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out`；第二轮结构化 VDM 完成于 612.705 s。
- 692.694 s：只拔 HDMI 的 `drm_connector_oob_hotplug_event`；735.072 s：`gcc_usb3_prim_phy_pipe_clk already disabled/unprepared`；825.924/825.953 s：再次 PHY timeout；989.958 s：`failed to enable ep0out`；995.322 s：`qmp_combo_typec_mux_set` 重复关钟告警。
- 以上说明 DP/UG03 窗口中 QMP PHY/时钟与角色切换时序异常与 Hub 缺失同处一段启动周期，但时间先后不能单独证明因果；且 DP/UG03 与角色包/DR01 之间有厂商包/Gadget 服务差异，不是严格单变量。

## 2. 源码边界核对

- **FSA4480**（`drivers/usb/typec/mux/fsa4480.c`）：处理 Type-C SBU/AUX/USB 音频切换。`TYPEC_DP_STATE_D/F` 设置 `ENABLE_USB | ENABLE_SBU`；`C/E` 仅设置 `ENABLE_SBU`；`TYPEC_STATE_SAFE`/`USB` 走 USB 使能。它不负责 USB2 D+/D- 数据线本身（SBU 是 AUX/CC 辅助通路），不能仅从 FSA4480 推断 USB2 Hub 丢失。
- **PS5169**（`drivers/usb/typec/mux/ps5169.c`）：处理 SuperSpeed lanes/重定时器与 QMP mux 转发。`TYPEC_DP_STATE_D` 与 C/E 的转发不同；它不承载 USB2 D+/D-。若只是 PS5169 方向错误，应优先表现为 USB3/SuperSpeed 或 DP AUX 异常，不应单独解释 USB2 根端口的 `Connected + Link:Polling`；但需以端口轨迹验证。
- **QMP combo**（`phy-qcom-qmp-combo.c`）：USB3/DP PCS 公共资源与模式切换。历史 DP/UG03 使用的 QMP 模块与本地基线相同，但当前实机 `boot_a` 已是 #04 QMP01（修复返回值传播、`com_resources_on`/`usb_pipe_clk_on` 所有权和失败回滚）；DP/UG03 的 612–995 s 告警来自 QMP01 之前的旧包，不能直接把旧 QMP 重复关钟归到当前 QMP01 上。QMP 是否间接影响 USB2 根端口需当前基线单变量复测。
- **DWC3/xHCI/TCMP**：`__dwc3_set_mode()` 在 host/device 切换时做 core soft reset、`dwc3_host_init`/`dwc3_gadget_init` 与角色工作队列；`tcpm.c` 在 `DR_SWAP_CHANGE_DR` 注销并重新发现模式，`altmodes/displayport.c` 负责 enter/configure/remove。历史日志中已见 `DR_SWAP_CHANGE_DR -> SNK_READY` 与 xHCI bus 注册，但缺少同次 DP Configure 前后逐事件 USB2 PORTSC（PLSC/CCS/PED/CSC/PR）、xHCI IRQ、PS5169/FSA4480 状态和 QMP mux 转发记录。

## 3. 离线裁定与缺口

- **裁定**：证据足以确认 #02 是真实存在的共存问题：DP/UG03 出图成功，但在 UFP→DFP/DP Alt Mode 过渡后只有根 Hub，无坞内下游 Hub；USB2 根端口有连接变化却停在 Polling，USB3 根端口无连接，过流计数为 0。离线无法在现有材料中唯一归因到 QMP 时钟/FSA4480/PS5169/TCMP/坞本身或 USB2 PHY。
- **主要待区分假设**：
  1. DP Alt Mode 进入/退出期间 QMP/PS5169/FSA4480 的 mux/供电顺序导致坞内 Hub 复位或 USB2 上游端口未完成握手（dock 侧行为或 CC/mux 时序）；
  2. DWC3/USB2 PHY 在角色切换与 DP Alt Mode 下没有正确 reset/恢复，根端口保持 Polling；
  3. 历史 DP/UG03 与角色包/DR01 的版本差异（Gadget/USB Port 服务、vendor）导致跨包结果，不是纯 DP 功能本身。
- **最小下一取证（需安全现场/用户条件，禁止带坞合盖/息屏/自动重训）**：
  - 固定同一坞、同向、同供电，不以“实际出图”代替 Hub 枚举；用已配对无线旁路只读采集；
  - 从接坞前开始连续记录 `usb1-port1/state`、`usb2-port1/state`、xHCI PORTSC、`dmesg` 中 xHCI/DWC3/QMP/PS5169/FSA4480/TCMP 事件、`card0-DP-1` 状态，覆盖一次 DP Configure 及“只拔 HDMI 保留 PD”；
  - 先用相同 UG03 配角色包与 DP 包做严格单变量，并分别测空坞/预插 USB 外设；再在安全条件允许时比较当前 QMP01 基线（不刷入其他候选）。
  - 在上述证据前不改 QMP/PS5169/FSA4480/TCMP 源码，不做猜测性补丁；本轮没有新增候选或设备改动。
