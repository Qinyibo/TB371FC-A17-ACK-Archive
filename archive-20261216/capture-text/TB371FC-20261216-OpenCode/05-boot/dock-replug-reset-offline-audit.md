# #05 拔坞/接回电脑附近异常重启 · 离线证据审计

- 时间：2026-12-16（OpenCode-1216-A，接班号 75）
- 类型：纯离线证据核对；未操作设备、未拔插、未重启、未刷写、未改源码或产品树。
- 证据：`D:/capture/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md` #05 条目；`TB371FC-A17-LONG-RUN-V3.7.1-LIVE-20261215*.md`；`D:/capture/TB371FC-20261216-Gemini-Review/topics/C-Dock-DP-QMP.md`；`D:/capture/TB371FC-20261215-P0/USB3/DockWR02/dp-pc-return03.log`、`dp-return-pc.txt`、`dp-return01.log`；`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 4e/4f；`Recheck/Garble/garble-01..03.txt`、`baseline-after-reboot.txt`、`after-usb-reconnect.txt`、`Recheck/Ramoops/`。

## 1. 已有事实与边界

### 原始 #05 事件
- V3.8 #05 记录：首次外接屏切回时机主报告重启；前后 uptime、`system_server` PID 改变；重启后 `ro.boot.bootreason=reboot`、`/sys/fs/pstore` 为空；当轮不能精确区分拔坞与插电脑的先后。随后两次按“先拔 HDMI 再回电脑”操作未再重启（不能据此关闭原缺陷）。
- 原始事件缺少同轮连续双通道日志、精确操作时序、重启前最后 dmesg/logcat、启动后 bootstat/pstore 第一现场，故只能确认“发生过一次异常重启”，不能定因。

### 可复核的重启/恢复现场（不要与 #05 混为同一事件）
- `Recheck/Garble/garble-01..03.txt`（同一次启动 `boot_id=5c5d3b36-b5e4-44ff-8b38-0c1f9de37b73`，uptime 约 13947–14204 s）记录了带坞+HDMI 时霍尔旧进程被手动启动、合盖触发 s2idle 失败、DP link training `ret=-110`、DSI 重建后 `TB371FC_SNAP`/花屏，以及 14108.582 s `dwc3 failed to enable ep0out`、14114.680 s QMP pipe_clk 重复关钟告警、14115.002/14115.968 s `qcom,pmic-typec ... Initiating hard-reset, which might result in machine power-loss.`。这些是 #04/#36/#HALL 的已知现场，不是原始 #05 拔坞重启的完整时序。
- 同一 `boot_id=5c5d3b36...` 在 `garble-01.txt` uptime 14204.81 s 仍能采集，说明 TCPM PD Hard Reset 本身并不立即等于整机重启（也与 `C-Dock-DP-QMP.md`“不要把 PD Hard Reset 当整机重启”一致）。
- `Recheck/Garble/baseline-after-reboot.txt`：新 `boot_id=72cc937b-16ce-4533-821b-478179ed1573`（uptime 152.47 s、`sys.boot_completed=1`），`ro.boot.bootreason=reboot`，`persist.sys.boot.reason.history` 含 `reboot,...` 及更早 `bootloader,...`/`reboot,shell,...`；`/sys/fs/pstore` 空；`DP-1 disconnected/disabled`、`DSI-1 connected/enabled`；电池 83%、电压 4184 mV。该次新旧 boot 切换与 #47 现场记录同段，但无法仅凭时间相邻判定是 #05 原始事件还是花屏后的恢复重启。
- `Recheck/Garble/after-usb-reconnect.txt`：同 `boot_id=72cc937b...`、uptime 43.92 s、`sys.boot_completed=1`，USB 输入设备（含 17EF:6175 键盘/触控板）在线、`DP-1 disconnected/disabled`，属于重启后恢复状态。

### 后续插拔/受电对照
- `DockWR02/dp-pc-return03.log`：同一窗口内可见 TCPM 正常状态机 `SNK_READY -> SNK_UNATTACHED -> TOGGLING -> SNK_ATTACH_WAIT -> ... -> SNK_READY`，中间的 PD Hard Reset 重试（745–747 s）最终在 747.286 s 回到 `SNK_READY`，未伴随整机重启；`dp-return-pc.txt` 显示 `uptime 775.17 s` 时 `host [device]`、`[sink]`、`default`、UDC `configured`、充电中。
- `dp-return01.log`（另一启动/窗口）显示 `SNK_WAIT_CAPABILITIES -> SNK_UNATTACHED -> TOGGLING` 在 4.8–4.99 s 的异常 Type-C 起始序列；这是 #06/#03 相关的供电/角色状态证据，不能直接证明 #05 的复位源。
- `dp-reverse-return.txt` 记录另一窗口 `dwc3` ep0out 失败与 `not attached`，仍属 #03/#02 现场。

## 2. 离线归因分析（可证伪假设）

| 假设 | 支持证据 | 反证/缺口 |
|---|---|---|
| A. 供电瞬态/VBUS 跌落或 PD Hard Reset 触发整机复位 | 历史 #05 与拔坞/接回电脑相邻；现场有 12 V/1.58 A、APSD FLOAT 1600mA、`Initiating hard-reset` 记录；`bootreason=reboot`、pstore 空可由非内核 panic 复位产生 | 同 boot `garble` 在 PD hard-reset 后仍可采集；后续多次拔插/回电脑未重启；缺同轮 VBUS/净电流/PMIC reset reason/PON 寄存器与主机端口事件，无法证明供电导致整机复位 |
| B. DWC3/TCMP 角色切换、DP Alt Mode teardown 或 QMP/PS5169/FSA4480 mux 错误导致内核异常/挂死后重启 | 相邻现场有 `DR_SWAP_CHANGE_DR`、`phy initialization timed-out`、`pipe_clk already disabled`、`failed to enable ep0out`、DSI 重建花屏 | 这些是 `garble` 的带坞合盖/睡眠恢复窗口，原始 #05 当轮没有同轮 dmesg；`bootreason=reboot` 不指向具体驱动；无 panic/oops 原始日志 |
| C. 有序用户态重启（看门狗/服务/系统触发）被误记为硬件异常 | `ro.boot.bootreason=reboot` 与 `/sys/fs/pstore` 空可与有序重启相容 | 缺重启前 logcat、`system_server`/watchdog、`reboot` 调用者、`reboot,shell` 之外的详细 bootstat；无法区分用户/系统主动重启与异常复位 |
| D. 原始事件与后来的 `garble` 花屏重启是不同事件，仅由记录拼接产生关联 | #05 原始记录只有 uptime/PID/bootreason；`garble` 是合盖+带坞睡眠失败后恢复阶段 | 缺明确时间戳/同 boot 标识连接原始 #05 与 garble reboot，不能把 garble 直接当作 #05 证据 |

- **裁定**：现有证据只能确认曾发生一次异常重启且启动原因记录为 `reboot`、pstore 空；不能区分硬件/供电/PMIC 复位、内核异常重启、有序用户态重启或事件拼接。`pstore` 空既不能证明是正常重启，也不能证明是硬件复位：默认 ramoops `max_reason=2` 只覆盖部分 oops/panic 类型，且保留区是否被清除/写入失败另属 #43；RP01 更改 `max_reason` 的路线已验证无收益并回退，不得重复。
- 本轮缺少的决定性证据：重启前最后一段双通道日志、精确拔插顺序与时间、`ro.boot.bootreason`/bootstat/PMIC reset reason 同次启动上下文、重启前 VBUS/净电流、DP/HPD/TCMP 事件，以及重启后首个 dmesg/pstore。没有这些证据时不改电源、USB、QMP 或重启策略。

## 3. 最小下一步取证条件（需用户/安全现场）
1. 仅在机主明确在场、愿意配合且可保障无线旁路与回退时，按 V3.8 顺序操作：先保持无线只读采集和主机日志时间线；先只拔 HDMI，确认 HPD 降低、外屏退出，再断坞回电脑；不带着画面强拔、不带坞合盖、不自动重置、不反复复现。
2. 同次启动保存：`/proc/uptime`、`/proc/sys/kernel/random/boot_id`、`system_server` PID、`dmesg`/`logcat` 尾部、`/sys/fs/pstore` 列表、`ro.boot.bootreason`、`persist.sys.boot.reason.history`、PMIC/TCMP 只读状态与 VBUS/净电流；若异常重启立即停手，先保存断联前主机侧尾部与重启后第一现场。
3. 与 #06/#02/#03/#04 分事件记录：仅当同轮有完全日志与时间锚点时，才把供电、DP HPD、角色切换或 QMP 告警归因到 #05；没有跨重启证据不重复危险复位或合盖场景。

## 4. 交付
- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/05-boot/dock-replug-reset-offline-audit.md`，已同步 hub；未新增隔离补丁或刷写候选，未修改既有 `#36/#03/#10/#01` 候选与设备状态。
