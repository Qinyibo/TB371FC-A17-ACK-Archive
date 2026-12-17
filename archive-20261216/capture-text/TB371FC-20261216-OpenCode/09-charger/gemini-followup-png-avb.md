# #09 Gemini 复核后续：PNG 6 帧格式与 AVB/verity 静态补证

- 时间：2026-12-16（OpenCode-1216-A，接班号 105）
- 类型：纯离线文件/既有日志核对；未操作设备、未刷写、未改候选。

## 1. 三张 PNG 格式核对（源图与候选哈希一致）

使用 Pillow 与 PNG chunk 解析核对 `system/core/healthd/images/` 三张源图（与 CHG02 内文件 SHA-256 一致）：
- `battery_fail.png`：PNG，120×186，灰度 L，单帧，SHA256 `a6adc7aaeee6bb1db8ad1dc3d6c2185b166fa106286092d300bfbb0aefae00a2`。
- `battery_overheat.png`：PNG，180×180，调色板 P（含 transparency），单帧，SHA256 `32be74d87afd0215f08a48bbc1645d5ff6baa879726604b13123d115a6ab8328`。
- `battery_scale.png`：PNG，120×1116，调色板色型 3、位深 4，含 `tEXt` chunk `Frames\0 6`；1116/6 = 186 px 每帧，与 `healthd_mode_charger.cpp` 的 `InitDefaultAnimationFrames()` 6 帧默认动画要求匹配；SHA256 `7c95e165f9696d9aa61cf5abcb5cbbafd6a00e3ebb50ac20e1fbc533834a8cfe`。
- 说明：默认图是 AOSP 通用分辨率（120 宽），minui 按屏幕/DRM 显示路径绘制；6 帧结构已核，实际 1840×2944 内屏上的 UI 缩放/呈现仍需真机验证，不能以文件存在代替上机通过。

## 2. AVB/verity 与分区尺寸静态证据

- 既有启动日志 `D:/capture/TB371FC-20261215-P0/System-USB-ANR/kernel.log` 与 `Night-1216-0237/Recheck/DockLive/logcat-all.txt`：
  - cmdline：`androidboot.verifiedbootstate=orange`、`androidboot.selinux=permissive`；
  - `[libfs_avb] Returning avb_handle with status: VerificationDisabled`；
  - `[libfs_avb] AVB HASHTREE disabled on: /system`、`AVB HASHTREE disabled on: /vendor`；
  - `apexd: File-backed mount is disabled: ro.boot.veritymode=`（为空）。
- 当前动态分区约束：check-vendor 门禁上限 `<= 580,661,248` B；PNO01 `110,534,656` B；CHG02 `110,538,752` B，远低于上限和分区容量。
- 结论：按既有同机只读证据，当前 `vendor_a=/vendor` 未启用 AVB hashtree/verity 强制校验，CHG02 大小在动态分区上限内，离线重打不会因当前 verity 状态卡挂载；但刷前仍必须在新一次启动重新只读核对 `ro.boot.verifiedbootstate`、`ro.boot.veritymode`、`/dev/block/mapper/vendor_a` 尺寸/回读与 PNO01 回退，不可用旧日志代替门禁。长期仍应通过正式 Soong `charger_res_images_vendor` 构建，而不是手工重打作为发布路径。
- 仍需补证/现场：历史“关机背光未灭+光标”到底属于原内核未关完、进 charger 服务失败、无首回调还是纯绘制失败，必须按前一份报告的只读判据在同一次关机/重启留证；当前不把 CHG02 视为已解决 #09。
