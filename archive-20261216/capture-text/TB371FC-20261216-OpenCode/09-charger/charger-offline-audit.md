# #09 正常关机、闪烁光标与离线充电 UI · 离线核对与 CHG02 隔离候选

- 时间：2026-12-16（OpenCode-1216-A，接班号 87）
- 类型：离线源码、镜像与隔离资源候选验证；**未操作设备、未关机、未刷写、未改共享源码或产品树、未提交**。
- 依据：`D:/capture/TB371FC-20261215-P0/Gemini-05-11/05-Poweroff-Charger.md`、`D:/capture/TB371FC-20261215-P0/Charger-Resources01/`、`Night-1216-0237/Recheck/PNO/vendor-pno01.img`、当前 clean 内核 `out/.config` 与 `D:/capture/TB371FC-20261215-P0/System-USB-ANR/kernel.log`；AOSP17 源码 `system/core/healthd/healthd_mode_charger.cpp`、`hardware/interfaces/health/aidl/default/ChargerUtils.cpp` 与 README、`system/core/init/reboot*.cpp`、`frameworks/base/.../ShutdownThread.java`、`PowerManagerService.java`、内核 `kernel/reboot.c`、`drivers/firmware/psci/psci.c`、`drivers/gpu/drm/msm/msm_kms.c`、`system/sepolicy/private/{charger_type,charger_vendor,hal_health}.te`。

## 1. 当前实装状态与事实

- 当前设备记录的 `vendor_a=PNO01`（`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`）。只读镜像核对确认 **PNO01 不含** `/etc/res/images/default/charger`（`dump.erofs` 读 inode 失败），也不含 `/etc/res/values/charger`。因此离线充电资源修复目前**尚未实装**。
- 旧 `CHG01`（`200fffd0...`）基于 `FW06`，相对其只增 4 目录和 3 张 PNG；按 V3.8 约束**不得直接刷 CHG01 覆盖 PNO01**。
- 板级 `health/android.hardware.health-service.tb371fc.rc` 已定义 `vendor.charger /vendor/bin/hw/android.hardware.health-service.tb371fc --charger`：`class charger`、`seclabel u:r:charger_vendor:s0`、`user/group system`、`group wakelock input`、`capabilities SYS_BOOT`、`/dev/kmsg w` 及 pstore/last_kmsg 只读权限。二进制在 `file_contexts` 标为 `hal_health_default_exec`；AOSP vendor sepolicy 的 `hal_health_default.te` 有 `domain_trans(init, hal_health_default_exec, charger_vendor)`，`charger_type.te` 向 `charger_vendor` 提供 graphics/input/pstore/sysfs_batteryinfo 等权限，`hal_health.te` 提供 health 公共权限，未发现离线权限阻断。
- `health/main.cpp`：用 `InitHealthdConfig`，指定 `batteryChargeCounterPath=/sys/class/power_supply/mm8013/charge_now`，`Tb371fcHealth` 对当前方向取反；`--charger` 调 `ChargerModeMain(health, ChargerCallback(health))`。`ChargerUtils.cpp` 的 `LoopCallback` 将 `Health::OnHealthInfoChanged` 转发给 `Charger`，心跳先执行业务 `OnHeartbeat`，并共享 `OnInit/OnPrepareToWait`。

## 2. 离线充电资源与 charger 状态机核对

- AOSP AIDL health 的 vendor NDK 路径（`healthd_mode_charger.cpp`）在 `/vendor/etc/res/values/charger/animation.txt` 不存在时会 `parse_success=false`，**回退到 `BASE_ANIMATION`**，资源根为 `/vendor/etc/res/images/default/`，默认 `battery_scale.png`、`fail_file=battery_fail.png`、`overheat_file=battery_overheat.png`；`InitDefaultAnimationFrames()` 定义 6 帧，且要求 `battery_scale.png` 帧数等于 6。因此缺 `animation.txt` 不是必然失败，当前 3 张默认 PNG 就能走默认动画；真正缺失的是整个 `charger` 目录（PNO01 事实）。
- `OnInit`：先 `dump_last_kmsg()`、`ev_init()` 注册输入 epoll，再 `InitAnimation()`、`InitHealthdDraw()`，随后加载 `fail/overheat/scale` 图像；`healthd_config` 的 `boot_min_cap_` 从 health HAL 配置取得，当前参考配置为 0；`cur_level` 初值为 0。
- `OnHealthInfoChanged`：首份电池回调把 `have_battery_state_` 置真、重置/启动动画并请求禁用 suspend；之后更新 `health_info_`。仅当 `ro.charger_mode_autoboot=true` 才有自动启动/重启分支（当前未设置）。
- `HandlePowerSupplyState`：**`!have_battery_state_` 直接 return**，因此未收到首份电池回调时不会进入拔线 10 秒倒计时，也不会 `reboot(RB_POWER_OFF)`；倒计时由 `ro.product.charger.unplugged_shutdown_time` 可覆盖，当前正常系统未设覆盖值。`have_battery_state_` 为真且拔线后倒计时归零才会调用 `RB_POWER_OFF`。
- `ProcessKey(KEY_POWER)`：按键盘状态处理；未满 `POWER_ON_KEY_TIME`（2 秒）时设置检查定时、启动动画和解 suspend；满 2 秒后仅在 `ro.enable_boot_charger_mode` 为真或 `batt_anim_.cur_level >= boot_min_cap_` 时设置启动属性或 `reboot(RB_AUTOBOOT)`。**该路径不依赖首份电池回调**，但长按是否被输入层收到、是否处于 charger 模式仍需现场日志区分。
- `UpdateScreenState`：`!batt_anim_.run` 或 `healthd_draw_==nullptr` 可直接返回；`BatteryStatus::UNKNOWN` 会等待并最多延迟 5 秒；绘制失败/无帧只影响画面，不应单独推断按键或拔线逻辑全失效。
- 证据摘录归档于 `09-charger/`：`healthd_animation_paths.txt`、`healthd_logic_150_600.txt`、`healthd_init_and_draw.txt`、`ChargerUtils.txt`、`health_aidl_readme.txt`。

## 3. 正常关机路径与闪烁光标来源候选（非定因）

- **用户态到内核**：`ShutdownThread` 完成清理后调用 `PowerManagerService.lowLevelShutdown(reason)`，写入 `sys.powerctl=shutdown,<reason>`；init 的 `DoReboot()` 打印 `Reboot start, reason: ...`，最终 `RebootSystem(ANDROID_RB_POWEROFF)` 打印 `Reboot ending, jumping to kernel` 并调用 `reboot(LINUX_REBOOT_CMD_POWER_OFF)`；内核 `kernel_power_off()` 依次执行 `kernel_shutdown_prepare`、`do_kernel_power_off_prepare`、`syscore_shutdown`，打印 `Power down`，再 `machine_power_off()`；本机 `pm_power_off=psci_sys_poweroff` 发 `PSCI_0_2_FN_SYSTEM_OFF`；MSM DRM 的 `msm_kms_shutdown()` 会调用 `drm_atomic_helper_shutdown()`。
- **当前内核确有 fbcon/fbdev**：clean `.config` 为 `CONFIG_DRM_FBDEV_EMULATION=y`、`CONFIG_DRM_MSM_KMS_FBDEV=y`、`CONFIG_FRAMEBUFFER_CONSOLE=y`、`CONFIG_VT_CONSOLE=y`；历史启动日志命令行为 `console=ttyGS0 ... loglevel=8`，dmesg 明确记录 `Console: switching to colour frame buffer device 368x115`、`fb0: msmdrmfb frame buffer device`。因此“左上角闪动光标”有明确的内核 fbcon 光标机制来源；它说明某个时刻 fbcon 可见，**不能单独证明**系统停在原内核末段、已进入 charger 模式或只是 SurfaceFlinger 退出。
- **仍需区分四层**：原启动未走到 `Power down`/PSCI（内核/驱动/显示 shutdown 卡住或尚未执行到）；已进 charger 模式但 `vendor.charger` 启动失败或未初始化显示；已进 charger 但收不到首份电池回调；仅绘图层失败/黑屏但按键拔线逻辑仍可工作。历史同轮缺：`boot_id`、`boot mode/ro.bootmode`、`uptime`、`bootreason/history`、内核末段日志、PMIC reset reason、VBUS/净电流、`vendor.charger` 状态、`/sys/fs/pstore`、显示/背光与 DRM 状态；历史 dmesg 的 `metadata was not cleanly shutdown` 只能佐证之前有过非正常关机，不能定本次根因。**禁止用关闭 fbcon 或只关背光冒充关机成功，也不以光标/断联/按键无反应单项归因。**

## 4. 隔离候选 CHG02（基于 PNO01 仅加充电资源）

- 位置：`D:/capture/TB371FC-20261216-OpenCode/09-charger/candidate/vendor-chg02.img`
- 大小：`110,538,752` B；SHA-256：`af8ed7c3b01748e979130afa72ccb52baccd7813a2791f62ceedb2256b875e63`。
- 构建方式：在独立 WSL 目录 `chg02-open-1216d` 复制 PNO01 的 EROFS 源树/`fsconfig`，用 AOSP host `mkfs.erofs` 1.8.3（`-T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 -Eforce-inode-extended --mount-point=/vendor --fs-config-file=fsconfig`）先打 `control.img`，再按 AOSP `charger_res_images_vendor` 规则增加 4 个目录与 3 张 PNG，打包两次 `vendor-chg02.img`/`repeat.img`，两次字节一致。
- **基线核验**：`control.img` 与 `vendor-pno01.img` 均 110,534,656 B、696 条目；挂载后按路径逐项比较（mode/uid/gid/全部 xattr/内容 SHA-256/符号链接目标）`VERIFY_OK same`、零差异。**说明**：`control.img` 字节 SHA-256 为 `aee46bcd...`，与 PNO01 原始 `a3e011a7...` 不同；差异来自本次重打使用 host mkfs 的 inode checksum/布局字段，不是内容或属性变化；本候选基于同一内容树仅加资源，非原镜像的字节级增量。禁止把它当作 PNO01 原哈希回退包。
- **候选核验**：`fsck.erofs` 通过；挂载候选与挂载 PNO01 逐项比较 `VERIFY_OK add`：696 → 703 条目，缺失 0、已存在条目变化 0，新增恰好 7 项：
  - `etc/res`、`etc/res/images`、`etc/res/images/default`、`etc/res/images/default/charger`：目录，`0:2000`，0755，`security.selinux=u:object_r:vendor_configs_file:s0`；
  - `battery_fail.png`（`a6adc7aa...`）、`battery_overheat.png`（`32be74d8...`）、`battery_scale.png`（`7c95e165...`）：文件，`0:0`，0644，同 `vendor_configs_file` 标签，图片哈希与 AOSP 源一致。
- 未重跑完整 Soong；未改产品树/未提交/未刷入。候选仅作离线准备，上机前必须重新核对当前设备槽位/基底哈希、回退到已验证 PNO01（`a3e011a7...`）的精确命令与 Gemini 复核。
- 验证材料：`09-charger/build-chg02.log`、`build-chg02-isolated.sh`、`verify-inventory.py`、`candidate/vendor-chg02.img`、`candidate/vendor-chg02.img.log`、`candidate/fsconfig-pno01-charger.txt`。

## 5. 结论与下一步（需有人值守）

1. #09 尚未解决：当前 PNO01 无可用的离线充电资源；CHG02 已做好隔离候选与离线验收，未上机。
2. 现场按 V3.8 先做**纯电池正常关机**，记录关机前最后 ADB/内核日志尾部、断联时间与重启后第一现场（`boot_id`、uptime、`ro.boot.bootreason`/`ro.bootmode`/`ro.boot.bootreason.history`、PMIC reset reason、VBUS/电池、`/sys/fs/pstore`、DRM/背光/console 状态）；若纯电池也停在光标/背光，优先查内核 shutdown/PSCI 链路，不先改资源。
3. 再做外供对照，区分“正常进 charger 但服务失败/无首回调/纯绘制失败”；若需验证 CHG02，须在最新同基底核对并完成刷前门禁，保留 PNO01 回退与哈希；禁止带坞/息屏/合盖组合测试，不以关闭 fbcon/背光代替关机成功。
