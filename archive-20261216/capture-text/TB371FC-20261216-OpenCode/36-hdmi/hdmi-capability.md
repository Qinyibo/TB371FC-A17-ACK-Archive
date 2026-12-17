# #36 HDMI 完整能力和持续热插拔 · 离线核对

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 8）
- 类型：离线只读核对，未热插拔、未带坞息屏/合盖/自动重训、未刷写
- 证据：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/DockLive/after-connect.txt`、`dock-detail.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Garble/garble-01..03.txt`
  - `D:/capture/TB371FC-20261216-Gemini-Review/topics/C-Dock-DP-QMP.md`（历史 2560×1440@60、EDID 256B、HPD=1、只拔 HDMI 后 HPD=0 证据）
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 第 4e/4g 节

## 1. 已实测通过（不重做）
- 带电坞 + HDMI：内外屏同时存在，`HDMI 屏幕` 为 `2560x1440@59.96793`（2560×1440@60），`card0-DP-1 status=connected, enabled=enabled`；机主历史确认正反插均有画面（2 lane HBR2，HPD=1，EDID 256 B）。只拔 HDMI 时 HPD=0、EDID 0、内屏正常（历史）。

## 2. 当前未验/缺口
- **4K 与高帧率**：EDID/modes 里列出了 3840×2160@30/24 等模式，但 Pin D 只有 2 lane HBR2 物理带宽，**不能由 EDID 列项推断 4K60 可用**；4K 是否被接受、实际时钟/带宽、HDMI 音频路由、HDR 均未实测。
- **带坞休眠恢复（与 #04 同域）**：同一次启动 13947–13962 s，合盖息屏触发 suspend 被 `fp_wakesrc` 中断 → `msm_dp_ctrl_link_train_1_2 ret=-110`、`link training on sink failed` → resume 重使能 DSI 后出现花屏与 `TB371FC_SNAP`（详见 #04 报告与 `Garble/`）。**禁止带坞息屏/合盖/自动重训/强制重训**。
- **热插拔/断开时序**：同一启动约 16:04:55 日志有 `Display device added: HDMI 屏幕`；16:06:00 `Display device removed`；16:06:02 又 `added`；期间伴随 `DisplayPowerController ... screen_off`、`CoreBackPreview Window SystemUIDialog ...`（外接屏确认框）和 `SurfaceFlinger ... Failed to disable VSYNC for display 1: 2` / `Terminated`。热插拔时的 VSYNC/display 移除错误需单独离线核对，当前不要制造断连。
- 外接屏接入时的 `ExternalDisplayConnectionDialog`（“连接到外接显示屏”）属于 SystemUI 正常确认框；与 #47 下拉冲突关联，见 #47 报告。

## 3. 结论
- 2K60 正反插与只拔 HDMI 恢复为已有真机通过项；4K/HDMI 音频/HDR/带坞休眠恢复未通过。
- 下一步只做离线：对照 `msm_dp_ctrl_link_train_1_2` 与 QMP `dp_power_on/dp_aux_init`、PS5169 mux 状态，评估 DP 训练失败时撤销未完成状态并保住内屏的顺序；等 #04 修复和专项安全条件后再做真机。
