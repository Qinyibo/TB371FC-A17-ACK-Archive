# #HALL 键盘合盖与输入注册 · 离线状态核对

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 11）
- 类型：离线只读核对；未启动旧服务、未复制/删除设备文件、未带坞合盖/息屏
- 证据：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Hall/tb371fc-hall-lid`（从设备 `/data/misc/tb371fc-hall-lid` 只读取得的旧二进制 7696 B）
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Hall/manual-start.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 第 4b、4e、4h 节
  - `D:/capture/TB371FC-20261216-OpenCode/04-qmp/clock-ownership.md`、`36-hdmi/hdmi-capability.md`

## 1. 当前状态（事实）
- 当前 A17 产品 init（`aosp17/device/lenovo/tb371fc/rootdir/init.tb371fc.rc`）**没有** `vendor.tb371fc_hall_lid` 服务；`/vendor/bin/tb371fc-hall-lid` 不存在。旧实现（来自旧分支）是 `/data/misc/tb371fc-hall-lid` 残留二进制 + init 中 `service vendor.tb371fc_hall_lid /data/misc/tb371fc-hall-lid`、`on post-fs-data copy ...`、`setenv TB371FC_HALL_INVERT 1`，并订阅 SLPI 的 `bu52053nvx Hall Effect Sensor Wakeup`（qti.sensor.hall_effect，type 33171002），通过 `/dev/uinput` 注入 `EV_SW/SW_LID`。
- 设备上的 `sensorservice` 列表里确有 `bu52053nvx Hall Effect Sensor Non-wakeup/Wakeup`（type 33171002）；但当前正常启动没有任何 Hall 输入设备（`/sys/class/input` 无 `TB371FC Hall Lid Switch`）。
- 手动以 root 启动残留旧二进制（带 `TB371FC_HALL_INVERT=1`）后：出现 `TB371FC Hall Lid Switch` 输入设备（当时 `input10`），InputReader `Enabled: true`；这**只证明进程能创建 uinput 节点**，不是产品能力。
- **危险耦合**：同一次启动带坞+HDMI 时手动启用该旧服务，合盖触发 `SW_LID` → NVT 触控 suspend → s2idle 被 `fp_wakesrc` 中断 → `msm_dp_ctrl_link_train_1_2 ret=-110` → resume 重新 enable DSI 后机主看到花屏；重启后手动进程消失、系统恢复。详见 `Garble/` 与 #04 报告。故在 DP/DSI 休眠恢复与回滚隔离修复前，**禁止启用旧服务或任何带坞合盖测试**。

## 2. 判定
- #HALL 目前是**功能缺口**（无正式 Hall 合盖息屏/开盖亮屏），且不能通过恢复旧 `/data/misc` 进程解决：那样既不是正式产品集成，又会触发带坞花屏。
- 现有 `boot-kb01` 的键盘输入修复（`224daabf4`，6175 不再走 6127 detach 分支）不包含 Hall 服务。
- 键盘三输入节点（Touchpad/Keyboard/Consumer）在重启后自动注册，与 Hall 独立；不要混改。

## 3. 后续条件（不做未授权动作）
1. 先完成 #04 / DP 恢复失败时内屏隔离修复，并有安全回退与日志通道；在此之前 HALL 保持挂起。
2. 再离线评估正式原生集成位置（在已有 sensors HAL/产品 vendor 内实现，不新增临时胶水守护；核对真实霍尔器件、极性、`EV_SW/SW_LID` 与 Android 标准 lid 行为；移除旧 `/data/misc` 进程依赖与旧服务残留）。
3. 验收先做无坞开盖/合盖、抖动、键盘分离/重连与唤醒，再单独评估带坞场景；不得直接复制旧二进制进产品，不擅删用户数据。
