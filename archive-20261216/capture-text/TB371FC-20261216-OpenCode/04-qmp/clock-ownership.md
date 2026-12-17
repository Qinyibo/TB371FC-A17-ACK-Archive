# #04 QMP 初始化超时与 PIPE 时钟重复关闭 · 离线时钟所有权比对

- 时间：2026-12-16（接班号 2，会话 OpenCode-1216-A）
- 类型：**仅离线只读分析**，未改源码、未编译、未刷写、未操作设备
- 源码基线：`/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/phy/qualcomm/phy-qcom-qmp-combo.c`（用于 DP/KB01 内核构建的同源树；与 `N/04-qmp/QMP-REVIEW.md`、`N/04-qmp/qmp.patch` 对照）
- 现场证据（同一启动 `boot_id=5c5d3b36-b5e4-44ff-8b38-0c1f9de37b73`）：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/DockLive/after-connect.txt`（接坞+HDMI）
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Garble/garble-02.txt`、`garble-03.txt`（合盖息屏/唤醒花屏、再拆坞回电脑）
  - 历史同一启动对照：`D:/capture/TB371FC-20261216-Gemini-Review/topics/C-Dock-DP-QMP.md` 612–995 s 时间线与 `N/04-qmp/QMP-REVIEW.md`

## 1. 同一次启动的时间顺序（只列内核/QMP 相关）

| 运行时刻(s) | 事件 | 分类 |
|---|---|---|
| 13244.837 | `tb371fc smb5 icl req=500mA target=500mA ... aicl=0mA` | 正常供电协商 |
| 13249.861 | `smb5 icl req=1500mA target=1500mA ...` | 正常供电协商 |
| 13250.251 | `smb5 icl req=1580mA target=1580mA cfg=1550mA aicl=500mA` | 正常供电协商 |
| 13250.661374 | `dwc3 a600000.usb: request ... was not queued to ep0out` | 与 DP/角色切换同窗的 DWC3 现象（早于 QMP 超时 11ms） |
| **13250.672891** | `qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out` | **首个 QMP 故障**（PHYSTATUS 轮询超时） |
| 13250.691073 / .691579 | `gcc_usb3_prim_phy_pipe_clk already disabled` / `already unprepared`；栈 `dp_altmode_work → typec_altmode_enter → ps5169_retimer_set → typec_mux_set → qmp_combo_typec_mux_set+0xcc/+0xd4` | **清理/二次失败告警**（CCF 计数不平衡），不是新的 PHY 首错 |
| 13250.702763 | 第二次 `phy initialization timed-out` | 30ms 内再次失败（同窗口重复进入，需对齐调用次数） |
| 13250.769665 | `xhci-hcd ... new USB bus registered, assigned bus number 1` | 随后 xHCI 根 Hub 注册（仍只有根 Hub） |
| 13947.763 | `nvt_panel_disabling ... suspending touch before display disable` | 合盖/息屏（用户触发） |
| 13948.019 | `PM: suspend entry (s2idle)` | 进入挂起 |
| 13952.740 | `Pending Wakeup Sources: fp_wakesrc` / `Some devices failed to suspend` | 挂起被提前中断（指纹中断源） |
| 13959.791 | `msm_dp_ctrl_link_train_1_2 ... link training #1 on phy 0 failed. ret=-110` / `link training on sink failed` | **DP 链路训练超时**（与 QMP/USB PHY 超时同属 PHY/时钟状态异常候选，非同一调用栈） |
| 13961.638 | DSI PHY 重新 enable，`TB371FC_118 phy_enable_done ...` | 内屏重上电 |
| 13961.6–13962.0 | `TB371FC_SNAP` 抓取显示状态；用户可见**花屏** | 后果 |
| **14108.582361** | `dwc3 a600000.usb: failed to enable ep0out` | 拆坞/回连窗口 DWC3 启动失败 |
| **14114.680** | `WARNING ... clk_core_unprepare`，`gcc_usb3_prim_phy_pipe_clk already disabled`（随后同栈再次 `already unprepared`）；栈 `tcpm_snk_attach → tcpm_set_roles → typec_set_mode → ps5169_retimer_set → typec_mux_set → qmp_combo_typec_mux_set+0xd4` | **清理/二次失败告警**（同一 pipe_clk 被重复 disable/unprepare）；发生在 ep0out 失败之后 6 秒 |

> 时间戳来自同一启动的 dmesg 环形缓冲，只作为观测顺序，不把毫秒邻近直接当因果；同一窗口的 DWC3/QMP/DP 事件必须分开归类。

## 2. 源码所有权账本（`phy-qcom-qmp-combo.c`）

| 资源/计数 | 谁增加/持有 | 谁减少/释放 | 失败路径行为 |
|---|---|---|---|
| `qmp->init_count`（公共 PHY 使用者计数） | `qmp_combo_com_init(force=false)`：`if (!force && qmp->init_count++) return 0;`（line 3614）；`com_init` 的首次持有也依赖它 | `qmp_combo_com_exit(force=false)`：`if (!force && --init_count) return 0;` 后关时钟/稳压器 | `com_init(force=true)` 入口**不增加**计数，但错误路径 line 3698 无条件 `qmp->init_count--`；`N/04-qmp/qmp.patch` 仅把这里改为 `if (!force) qmp->init_count--`。`mux_set`/`switch_set` 直接调用 `com_init(force=true)`/`com_exit(true)`，不增加消费者计数（设计上由 `usb_init_count`/`dp_init_count` 持有）。 |
| `qmp->usb_init_count`（USB PHY 使用者计数） | `qmp_combo_usb_init` line 3898 `usb_init_count++`（仅在 com_init 和 power_on 都成功后）；`mux_set` line 4462–4464 在 USB3DP/USB3_ONLY 分支调用 `qmp_combo_usb_power_on()` 后 `if (!usb_init_count) usb_init_count++`（**忽略返回值**）；`switch_set` 不增减计数 | `qmp_combo_usb_exit` line 3919 `usb_init_count--`（在 power_off 和 com_exit 都成功后）；`mux_set` DP_ONLY 分支 line 4457–4458 `if (usb_init_count) usb_init_count--`；`mux_set` 切换前 line 4445–4446 若 `usb_init_count` 非 0 调 `qmp_combo_usb_power_off` | `mux_set` 在 `power_on` 返回 `-110`（超时）时，其内部错误路径已 `clk_disable_unprepare(pipe_clk)`（line 3856），但返回值被丢弃且 line 4464 仍把 `usb_init_count` 置 1。之后再次进入切换/退出时 line 4446/4379 再次调用 `qmp_combo_usb_power_off` → line 3866 再 `clk_disable_unprepare` → CCF 报 `already disabled/unprepared`。`switch_set` line 4384 同样忽略 `power_on` 返回值。 |
| `qmp->pipe_clk`（pipe 时钟） | `qmp_combo_usb_power_on` line 3815 `clk_prepare_enable`；`qmp_combo_runtime_resume` line 4043 在 `init_count` 非 0 时也 `clk_prepare_enable` | `qmp_combo_usb_power_on` 错误路径 line 3856；`qmp_combo_usb_power_off` line 3866；`qmp_combo_runtime_suspend` line 4021（`init_count` 非 0 时） | 软件引用计数必须与 `usb_init_count` 和 runtime PM 的持有严格一致。当前错误路径/调用者忽略返回值导致第一次超时后的清理与后续 `power_off` 对同一时钟重复 unprepare；`runtime_suspend/resume` 在本文件里没有 `phy_mutex`（是否由 PM core 串行需另外核对），与 `mux_set`/`switch_set` 的 `guard(mutex)` 不是同一把锁。 |
| `dp_init_count` / `dp_powered_on` | `dp_init` 仅在成功时 line 3733 `dp_init_count++`；`dp_power_on` 置 `dp_powered_on=true` | `dp_exit` line 3748 `dp_init_count--`；`dp_power_off` 清 `dp_powered_on=false` | `mux_set` 切换到非 DP 模式前若 `usb_init_count` 则 `power_off`，再 `com_exit(true)`/`com_init(true)`；`dp_aux_init` 仅在 `dp_init_count` 非 0 时调用。`dp_powered_on` 检查会把仍在使用 DP 的切换延迟（line 4438）。 |

## 3. 首错 vs 清理告警 结论

1. **13250 窗口的首个 QMP 故障**是 `qcom-qmp-combo-phy: phy initialization timed-out`（PHYSTATUS 轮询超时，`qmp_combo_usb_power_on` line 3815+）；它发生在 `dwc3 request was not queued to ep0out` 后 11 ms，属于同一 DP Alt Mode 进入窗口的并发/相邻现象，不能单凭时间先后断定谁先。
2. `gcc_usb3_prim_phy_pipe_clk already disabled/unprepared`（13250.691、14114.680）是 **clk framework 对重复 disable/unprepare 的计数告警**，是所有权账本错误（`power_on` 失败清理后 `usb_init_count` 仍被置 1、后续再次 `power_off`；或 `com_init(force=true)` 失败路径的 `init_count--` 误差）的**清理告警**，不是独立的“首次 PHY 超时”。
3. 14108.582 的 `dwc3 failed to enable ep0out` 早于 14114.680 的时钟告警 6 秒；14114.680 是 `tcpm_snk_attach → typec_set_mode → ps5169 → qmp_combo_typec_mux_set` 回连/角色切换时的第二次关闭告警。两者是不同驱动阶段的症状，不能合并为单一故障。
4. `N/04-qmp/qmp.patch` 只覆盖 **force=true 初始化失败时 `init_count--` 的负计数**；它**未覆盖** `mux_set`/`switch_set` 忽略 `qmp_combo_usb_power_on()` 返回值、以及失败后 `usb_init_count` 仍增加导致后续重复关钟的路径。当前不能宣称已修 PHYSTATUS 首次超时，也不能宣称已消除全部时钟告警。
5. 13959 的 `msm_dp_ctrl_link_train_1_2 ret=-110` 发生在挂起被 `fp_wakesrc` 提前打断后的 DP 唤醒/恢复路径；与 QMP USB PCS 超时共享“QMP Combo、pipe_clk、PS5169/DP 模式切换状态未一致”的硬件域，但并非同一时间/同一调用栈，应作为并列的 DP 恢复缺陷先做状态回滚隔离，不能用 USB PHY 补丁代替。

## 4. 离线候选方向（尚未改源码/未编译/未刷）

- 在隔离副本中评估 `qmp_combo_typec_mux_set()` / `qmp_combo_typec_switch_set()` 检查 `qmp_combo_usb_power_on()`（以及 `com_init(force=true)`）返回值，仅在成功时增加/保留 `usb_init_count`；失败时记录真实错误并避免后续错误 `power_off` 重复 `clk_disable_unprepare`。
- 与既有 `qmp.patch`: `err_decrement_count` 处加 `if (!force)` 合并为一个候选前，需分别做故障注入证明两个计数不变量；禁止与 DWC3 补丁同轮刷入。
- 离线测试判据：
  - 正例：正常 `USB3_ONLY → USB3DP → DP_ONLY`、换向、runtime suspend/resume 后 `usb_init_count`/`init_count` 与 `pipe_clk` enable_count 保持守恒，无 `already disabled/unprepared`。
  - 负例（故障注入）：`qmp_combo_usb_power_on` 返回 -110 后，切换/退出不得二次 disable pipe_clk，且下一次真实请求可干净重试；`com_init(force=true)` 失败不改变 `init_count`。
  - 真机仍需在无危险条件下接坞验证（不在本报告范围内；当前**禁止带坞合盖/息屏/自动重训**）。

## 5. 状态

- 仅完成离线比对；未写代码、未编译、未刷机、未操作设备。
- 现存候选 `N/04-qmp/qmp.patch` 不变；结论是“它只修 force 计数，不能覆盖本次实机复现的 mux/power_on 失败路径”，不是新补丁。
- 下一步：在隔离树做上述返回值和计数守恒的最小候选 + 离线注入回归，再交主控/机主审查；不进行带坞休眠实验。
