# #06 电脑直连能传数据、偶发供电离线 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 69）
- 类型：纯离线证据/源码审计；未操作设备、未插拔/重启/改 PMIC、未启泵提压、未改源码树或产品 Git。
- 证据：`D:/capture/TB371FC-20261216-Gemini-Review/topics/D-Power-PMIC.md`、`TB371FC-Gemini-Review-44.md`、`D:/capture/TB371FC-20261215-P0/USB3/DockWR02/before-pmic-restart.txt` / `after-pmic-restart.txt` / `pmic-20261216-*.log`、`USB3/UG01/charge.txt`、`D:/capture/TB371FC-20261215-P0/close-final-power.txt`；源码 `drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c`、`tools/power/pm8150b-live/tb371fc_charge_report.c`、`aosp17/patches/ack-61865/0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch`。

## 1. 既有现场证据核对

### 正常/异常对照
- 异常启动（已有记录）：有线 ADB `configured`，但 TCPM 在约 4.819 s 进入 `SNK_WAIT_CAPABILITIES` → 4.983 s `SNK_UNATTACHED` → 4.990 s `TOGGLING`；此后方向 `unknown`、无 partner、`pm8150b-usb-observed/online=0`，重插未恢复；同包正常重启恢复 `SNK_READY`、充电与净充入。
- `USB3/DockWR02/before-pmic-restart.txt`：`host [device]`、orientation `unknown`、`[sink]`、UDC `configured`，`Discharging`，电流 `1032000`（按当时电源节点读数），PMIC 启动日志在 3.5–6.95 s 有多条 `smb5 icl req=... target=... cfg=... aicl=...`，包括 `req=0 target=500` 与 `APSD result=0x01 floor=500mA`。`after-pmic-restart.txt` 则 `Charging`、`host [device]`、`reverse`、`[sink]`、UDC `configured`，电流 `-278000`（旧电量计符号约定下为净充入），APSD result=0x01 floor=500mA。说明同一硬件/线材在不同启动周期可处于不同 TCPM/供电状态，不能用一次正常重启否定异常。
- `USB3/UG01/charge.txt`：正常数据态 `connected=true`、`configured=true`、`sink_power=true`、`usb_charging=true`、UDC `configured`、speed high-speed。数据角色、UDC/ADB、VBUS 供电、CC/PD 状态是独立层，ADB 在线不能反证 CC 被识别。

### 供电路径与电量计读数
- `close-final-power.txt`（正常/另一时刻）：`mm8013` 为 `Discharging`、`current_now=237000`、`voltage=3839000`；`pm8150b-usb-observed` `ONLINE=1`；`smb1396-cp` `ONLINE=0`（泵禁用）；TCPM source `ONLINE=1`、5 V、current_max=0。
- `tb371fc_charge_report.c` 的 `pm8150b-usb-observed` 不是充电控制：`detect()` 在 `spmi ext reg 0x1310` bit4（USBIN plugin）且 `0x110b` 的 bit6/bit4/bit0 满足 `0x11` 模式时才返回 1；它只读寄存器并每 2 秒通知 `power_supply_changed`。因此 `online=0` 至少有“plugin 位未置”和“0x110b 电源路径位不符”两类可能；异常现场未同时保存这两个原始寄存器值，无法在离线区分。
- `tb371fc_charge_report` 自身为独立只读 OOT 模块（PNO01 等组合中存在）；不能把它的 `online=0` 当作 TCPM 状态、也不能当作电池净电流。

### 中断/时序证据
- `D-Power-PMIC.md` 记录：已验证能在短时跟踪到 `pmic_arb_chained_irq → periph_interrupt → 子 IRQ(cc-state-change/vbus-change/attach-detach) → pmic_typec_port_isr → tcpm_cc_change/tcpm_vbus_change`；正常拔线可见完整父分发和子回调。`DockWR02/pmic-20261216-*.log` 中正常/角色切换窗口确实可见 233/235/236 子 IRQ 与 `tcpm_cc_change`/`tcpm_vbus_change`、`dp_altmode_remove` 等事件。
- 但异常启动的 CC/VBUS/attach/detach 计数在重插附近“曾维持 3、1、3”，且缺少同一次异常启动的完整父/子 IRQ 与 TCPM 状态转移 trace；现有材料不能判断是 (a) CC/VBUS 物理未继续产生事件、(b) PMIC 子中断未上报/去抖状态卡住、(c) VBUS 供电被拉塌/端口保护、(d) TCPM 收到事件后状态机未回到 attach。不能从正常窗口的完整链路倒推异常窗口。

## 2. 源码层核对与可疑点

### A. `qcom_pmic_typec_port.c`（当前 clean 源文件）
- `tb371fc_smb5_apsd_icl_ma()`（约 438–455 行）把 `APSD_FLOAT(bit4)`、`OCP(bit1)`、`DCP(bit3)` 及 QC 类一起映射为 `TB371FC_SMB5_DCP_ICL_MA=1600mA`；`CDP`→1500mA，`SDP`→500mA。注释称“匹配原厂 SMB5 APSD 电流选择”。`tb371fc_smb5_apsd_work()` 读取 `0x1307 APSD_STATUS` 与 `0x1308 APSD_RESULT`，将 `apsd_target_ma` 写入 `port`，重试上限 4 次、间隔 1s，未完成则 4 次后放弃（保持安全 500mA 下限）。
- `tb371fc_smb5_set_icl_ma()`：`eff_ma = req_ma`；若 `sink_enabled && apsd_target_ma && req_ma <= 500`，取 `max(req_ma, apsd_target_ma)`；空值回落 `TB371FC_SMB5_SAFE_ICL_MA=500mA`；写 `0x1370 USBIN_ICL_CFG`，回读 `0x1370` 与 `0x1108 AICL_ICL_STATUS` 并以 `tb371fc smb5 icl req=... target=... cfg=... aicl=...` 记录。`tb371fc_smb5_set_sink(false)` 会清 `0x1344`、打开 AICL、写安全 500mA、清 `0x1342` override、恢复 `0x1366` 默认；`set_sink(true)` 会清 `apsd_target_ma` 并延迟 1 s 跑 APSD。
- 现场反例（`D-Power-PMIC.md` 供电反例）：电脑口/重接出现 `APSD result=0x10 floor=1600mA`（req=0 → target=1600mA cfg=1600mA aicl=500mA），另一次为 `APSD result=0x01 floor=500mA`；带坞为 1580/1550mA。也就是说电脑直连口被 APSD 归为 FLOAT 时，软件会请求 1.6A 并依赖 AICL/硬件限流；这与 #06“数据在线但偶发供电离线/重启后恢复”存在时间上的一致性，但现有日志没有同一次异常启动的 VBUS/Vbus 电流/主机口保护事件，**不能仅凭相关性定为根因**。
- 若后续要验证这一点，应作为 #10/#06 联合的单独受控实验（保持泵禁用），以电脑口 VBUS/电流表/主机端口事件和 TCPM/PMIC 原始寄存器为判据；不能直接改 FLOAT 映射或放宽/收紧保护阈值。

### B. `0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch`（仓库历史补丁）
- 该补丁通过 `power_supply` notifier 监听 `tcpm-source-psy-*`，在 PD/PPS 时写 `SMB5_USBIN_ICL_CFG`（把 `cmax` clamp 到 0.5–3 A），并在 `pm8150b_chg` 保存 `pd_online/usb_type` 等。它是旧 OOT/历史电源同步候选，和当前 `qcom_pmic_typec_port.c` 的 `tb371fc_smb5` 补丁属于不同层/不同版本；不能直接叠用或当成本次实装。
- 现场异常是 TCPM 卡 `TOGGLING`、方向 unknown、online=0，不是 PD 合约已成功后的 ICL 数值偏差；因此当前证据不支持把 #06 归因于该历史 PD sync 补丁本身。

### C. `smb1396-cp` 与电源观察模块
- 正常现场 `smb1396-cp ONLINE=0`（当前产品 `enable=0`）；#06 异常期间未见电荷泵启用证据，不能用升压/启泵解释或验证 #06。电源观察器 `pm8150b-usb-observed` 只是 `0x1310/0x110b` 的只读镜像，不修改供电。

## 3. 离线裁定与下一步最小取证（需现场/用户条件）
- **裁定**：当前证据确认 #06 是“TCPM/供电状态与 USB2 数据/ADB 状态脱节”的真实问题；可能涉及 PMIC 中断/去抖、CC/VBUS 物理/供电、以及电脑口被 APSD FLOAT 映射为 1600mA 的潜在过流/压降因素。**离线无法在现有材料中唯一归因；本轮不改源码、不做猜测性策略补丁。**
- 下一次现场若异常复现，仅在已配对无线通道下做只读采集（不写 PMIC、不强制角色、不重启 ADB、不启泵）：
  1. 同一次启动中保存 `pmic_typec_port` 所在 PMIC 原始寄存器 `0x1310`、`0x110b`、`0x1006`、`0x1007`、`0x1108`、`0x1370`、`0x1307`、`0x1308` 与 MM8013 电压/电流/温度，并记录读取时刻与 USB 数据状态；
  2. 同步 ftrace 采样 `pmic_arb_chained_irq`、`periph_interrupt`、`pmic_typec_port_isr`、`tcpm_cc_change`、`tcpm_vbus_change`、`tcpm_set_roles`/`tcpm_reset_port`（或对应 tracepoint），覆盖一次插拔/角色切换；
  3. 由同机重启与不重启对照区分“PMIC/CC 物理不恢复”与“TCPM 软件状态未回 attach”，并记录 Vbus/净充入；若无线因 s2idle 掉线，只保留现场，不重复拉通。
- 与 #10 的边界：本报告复用 #10 的 PPS/电芯审计结论；泵继续 `enable=0`。本轮没有新增源码补丁或刷写候选。

## 4. 本轮交付
- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/06-usb-power/usb-power-offline-audit.md`，并已同步 hub；未修改设备、产品源码、Git 或任何现有隔离候选。
