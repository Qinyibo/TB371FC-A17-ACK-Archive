# #36 DP 链路训练失败撤销顺序 · 离线核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 51）
- 类型：离线只读源码/日志核对；未上机、未带坞、未热插拔、未改源码、未自动重训。
- 源码基准：`/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c`、`dp_display.c`（与 #04 基线一致的 AOSP 6.18 分支快照）；片段已存档 `dp-ctrl-*.txt`、`dp-display-*.txt`、`garble-03-failure-context.txt`。

## 1. 现场日志时序（已有证据，不重做）
`Recheck/Garble/garble-03.txt` 同一启动：
- 13947.763 s：NVT 触控/面板开始 disable；13948.019 s `PM: suspend entry (s2idle)`；
- 13952.740 s：`Pending Wakeup Sources: fp_wakesrc`，`Some devices failed to suspend`；
- 13959.791 s：`[drm:msm_dp_ctrl_link_train_1_2] link training #1 on phy 0 failed. ret=-110`，随后 `[drm:msm_dp_ctrl_setup_main_link] link training on sink failed. ret=-110`；
- 13961.623 s：`PM: suspend exit`；13961.638 s：DSI PHY 重新 enable，随后 13962.000 s `TB371FC_SNAP`，机主目视花屏，随后无线/USB 枚举丢失。
- 该日志仅能证明 suspend 失败窗口内发生了 DP 训练失败及随后 DSI 恢复花屏；**不能仅凭现有日志断定是哪一次 on_link/on_stream 调用**（`setup_main_link` 错误来自 `msm_dp_ctrl_link_train`，可由 `msm_dp_ctrl_on_link` 或 `msm_dp_ctrl_on_stream` 内的 `msm_dp_ctrl_link_retrain` 调用）。

## 2. 源码核对发现（按影响排序）
1. **`msm_dp_ctrl_on_stream()` 忽略重新训练返回值**（`dp_ctrl.c:2462-2540` 附近）：
   - `if (force_link_train || !msm_dp_ctrl_channel_eq_ok(ctrl)) msm_dp_ctrl_link_retrain(ctrl);` 没有接收/检查 `int ret`。
   - 即使 `link_retrain` 失败（如 -110），代码仍继续 `clear_training_pattern`、`configure_source_params`、`config_msa`、`setup_tr_unit`、写 `REG_DP_STATE_CTRL = SEND_VIDEO`，再等 `wait4video_ready`。这会在链路未训练成功时启动视频状态机，并可能把失败延迟/放大到 display snapshot/DSI 恢复阶段。
2. **`msm_dp_ctrl_enable_mainlink_clocks()` 忽略 PHY 返回值**（`dp_ctrl.c:1779-1800`）：
   - `phy_configure(phy, &ctrl->phy_opts); phy_power_on(phy);` 返回值均未检查，只检查后续 `msm_dp_ctrl_link_clk_enable`。若 QMP 的 `typec_mux_set`/DP power_on 返回错误（#04 QMP01 已让 QMP 自己返回错误而非吞错），这里仍会继续使能 link clock 并进入 link training。
   - `msm_dp_ctrl_phy_init()`/`msm_dp_ctrl_phy_exit()` 同样未检查 `phy_init()`/`phy_exit()` 返回值。
3. **`msm_dp_ctrl_on_link()` 清理不完整/调用链未收口**（`dp_ctrl.c:2259-2385`）：
   - 训练失败分支会 `clear_training_pattern(DPHY_DPRX)`、`msm_dp_ctrl_deinitialize_mainlink()` 并返回 `-ECONNRESET`；`deinitialize_mainlink()` 依次 mainlink_disable、ctrl reset、link_clk_disable、`phy_power_off()`、`phy_exit()`、`phy_init()`（`dp_ctrl.c:1965-1987`）。
   - 但 `msm_dp_ctrl_core_clk_enable()` 的返回值在 `on_link` 入口未检查；而且 `on_link` 失败路径未关闭 core clocks（`core_clks_on` 仍可能为 true，由 `msm_dp_display_host_deinit` 另外管理），需要明确是否应在 display 层失败收口时 host_deinit。
   - `msm_dp_display_process_hpd_high()` 在 `on_link` 失败时只 `goto end` 返回错误；`msm_dp_display_usbpd_configure_cb()` 已先执行 `msm_dp_display_host_phy_init()` 并置 `phy_initialized=true`，失败后是否对称回退 `host_phy_exit`/`host_deinit`、清 `power_on` 与 mux/DP 状态，当前调用点未见明确撤销（需结合 `dp_display.c` typec mux 回调失败处理核对）。
4. **`msm_dp_ctrl_deinitialize_mainlink()` 的 `phy_exit()+phy_init()` 组合**：
   - 这是正常断开/重建 AUX 的既有逻辑，本身在 QMP common 资源二次关闭修复（#04 QMP01 `com_resources_on`/`usb_pipe_clk_on` 守卫）后不再产生 `already disabled/unprepared` 告警；但训练失败路径若同时遗留 stream/link/core clock 标志或 `power_on=true`，后续 disable/resume 顺序可能跳过清理（`msm_dp_display_enable()` 在失败时不置 `power_on=true`；而 `msm_dp_display_disable()` 在 `!power_on` 时直接 return 0，因此任何已开的 stream/link/PHY 资源必须由失败路径自行对称撤销）。

## 3. 建议的最小离线修补方向（尚未实施，需单变量评审）
- 首选独立补丁只动 `dp_ctrl.c`：
  1. `on_stream()` 接收并检查 `msm_dp_ctrl_link_retrain()` 返回值；失败时立即 clear_training_pattern，按已持有状态逆序撤销（如 `stream_clks_on` → pixel_clk disable；link_clk_disable；mainlink_disable/reset；phy_power_off/phy_exit；保留 AUX 所需的 init 时按现有规则重新 init 并汇报），返回错误，绝不写 `SEND_VIDEO`。
  2. `enable_mainlink_clocks()` 检查 `phy_configure()`、`phy_power_on()` 返回值；失败时回滚已做步骤并返回错误，杜绝继续训练。
  3. `on_link()` 失败分支补齐 core clock/phy/display 层对称清理，并确保 `host_phy_init` 状态回退（需与 `dp_display.c` 一起最小化修改，单独评审）。
- 该补丁属于 DSI/DP 显示恢复危险路径，禁止在无安全现场/无回退条件下自动上机；必须等 #04 带坞安全条件与专项复核后再做真机验证；本轮只交付离线审计，不改源码、不刷写。

## 4. 与 #04 的分工
- #04 已修复 QMP combo 资源计数/返回值检查/`com_resources_on`/`usb_pipe_clk_on`（提交在 `boot-qmp01.img`）；本次 #36 审计确认 DP 控制器侧仍忽略 `phy_configure/power_on` 和 `link_retrain` 返回值，二者是独立单变量，不能混刷。
- 结论：DP 训练失败的回滚存在明确可改进点（`on_stream` 忽略 retrain 失败为主要嫌疑），但当前证据不足以把它定为带坞花屏唯一根因；带坞休眠/花屏仍按 #04/#36 禁止场景处理。
