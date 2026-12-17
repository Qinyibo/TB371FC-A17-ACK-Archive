# 夜间续班记录（2026-12-16 05:55–06:35）

本文件只补充 02:37 交接后本班核实到的事实与已回退实验，不替代 `TB371FC-DeepSeek-HANDOFF-20261216.md`。

## 0. 最终在机状态（07:20 核验，已含 #32 键盘修复）

- `boot_a` = `boot-kb01.img`（DP 内核/DTB + 仅替换 ramdisk 内 `lib/modules/i2c-hid.ko`）：31657984 B，SHA-256 `12738a6650a52f4bfed2372624ce18945de3102bd649a99b3de47a13682147bd`（root 只读回读前 31657984 B 一致）。
- `vendor_a` = PNO01（未改动）。
- 槽位 `_a`，解锁（verifiedbootstate=orange），`sys.boot_completed=1`。
- Wi-Fi：overlay `config_wifiSwPnoEnabled` = true；`device_config get wifi software_pno_enabled` = true；`dumpsys wifi` `mSoftwarePnoEnabled = true`。
- 电量 99%，`status=3` 放电、`Max charging current: 0`（USB 接电脑，未见充电电流）。
- USB ADB `TB371FC-UNIT-A` 正常；本机无无线 ADB 监听（重启后 DHCP 地址变更，旧 `<LAN-IP>:41195` 失效，未新开端口）。
- 本班修改了产品仓库 1 个受跟踪文件 `aosp17/kernel/unified/0003-pogo-detach.patch`（仅收窄键盘 product 条件，未提交）；worktree 中他人未提交改动原样保留。其他改动均未落源码/未提交。

## 1. Gemini 复核归档

- 44 项完整复核（整份发出；等待完成后点回复自带复制按钮取得 26,104 字符全文并读完）：
  `D:\capture\TB371FC-20261216-Gemini-Review\Gemini-20261216-response-44.md`
- Wi-Fi 软件 PNO 默认值专项复核（2,706 字符）：
  `D:\capture\TB371FC-20261216-Gemini-Review\Gemini-20261216-wifi-pno.md`
- #43 ramoops 候选落地前复核（700 字符，结论“可刷”，另要求首启核 dmesg、若 pstore 仍空先确认 mount 再归因内存未保留）：
  `D:\capture\TB371FC-20261216-Gemini-Review\Gemini-20261216-ramoops-review.md`

## 2. Wi-Fi 软件 PNO 默认值核对（结论已定）

源码（`/mnt/aosp17/aosp17-qpr2-work`，可能与在机 DEX 有版本差）：

- `DeviceConfigFacade.java:424-425`：`DeviceConfig.getBoolean(NAMESPACE, "software_pno_enabled", false)`，默认 `false`。
- `WifiGlobals.java:589-592`：读取 `R.bool.config_wifiSwPnoEnabled`。
- `ServiceWifiResources/res/values/config.xml:749` 默认 `false`，`overlayable.xml:219` 可覆盖。
- `WifiScanningServiceImpl.java:2733-2741`：硬件 PNO 不支持时，必须资源与 DeviceConfig 同时为 true 才进 `SwPnoScanState`。

设备只读：

- `a479a7c74` 只把 `TB371FCWifi` RRO 装入 vendor，`config_wifiSwPnoEnabled` 资源为新装默认 true。
- `software_pno_enabled` 实际存于 `/data/system/users/0/settings_config.xml`（userdata，条目 `wifi/software_pno_enabled`，值 `true`，归属 root）。在 04:28 与 06:06 两次重启后均保持 true。
- 清 userdata/恢复出厂/`device_config delete` 后该键不存在，回落 false，软件 PNO 不会生效。
- Gemini 同意：不改 Wifi 模块/框架、不加脚本或守护进程时，AOSP 不存在给 `wifi` namespace 提供构建期默认值的机制（aconfig、`trusted_defaults`、`UpdatableDeviceConfigService`、RRO 均不行）；应记为“依赖上游/暂不能固化”。
- Gemini 另提的 RescueParty 直接重置、GMS Phenotype 覆盖在本机源码/设备未核实，仅作提醒，不计入已证事实。

## 3. 06:06 异常重启现场（新增事实）

- 05:55–06:05 仅做只读 adb 查询（含一次 `adb root` 重启 adbd 后只读查看 settings_config.xml）；06:05 前 uptime = 5257.98 s。06:06 左右 ADB 同时掉线，重连后 uptime 归零。
- 重启后：`ro.boot.bootreason` = `bootloader,bootstrap-apexd-failed`；`persist.sys.boot.reason.history` 最新项 `bootloader,bootstrap-apexd-failed,3929282`，此前两项为 `reboot,shell,...`。
- 在机 `/system/etc/init/apexd.rc` 中 `apexd-bootstrap` 带 `reboot_on_failure reboot,bootloader,bootstrap-apexd-failed`，说明有一次启动在 apexd-bootstrap 阶段失败并触发重启。
- `/sys/fs/pstore` 为空；`sys.boot_completed=1` 后系统正常。
- 已保存：`Recheck/Boot/reboot-0606.txt`、`Recheck/Boot/reboot-0606-pstore.txt`。
- 重启原因未定位（第一次复位的来源未知）。

## 4. #43 ramoops 实验（已做，验证无效，已回退）

只读审计：

- 在机参数：`console_size=524288`、`record_size=65536`、`max_reason=2`、`ftrace_size=0`、`pmsg_size=0`、`mem_size=1048576`、`ecc=0`、`dump_oops=-1`；`CONFIG_PSTORE_PMSG` 未开。
- `boot-dp.img` 解包 DTB：`/reserved-memory/ramoops@9e400000` 只有 `compatible/reg/record-size/console-size`，无 `max-reason`、无 `pmsg-size`，故走默认 `KMSG_DUMP_OOPS(2)`。
- 本机源码 `kernel/reboot.c`：`kernel_restart()` 调 `kmsg_dump(KMSG_DUMP_SHUTDOWN=4)`；`kernel/printk/printk.c` 在 `reason > dumper->max_reason` 时跳过 dumper。因此默认配置下有序重启不写 dmesg-ramoops。

候选与实机结果（单变量：只改 DTB 一个 u32 属性）：

- 离线构建：`boot-rp01.img` 31657984 B，SHA-256 `629f0ab82a3798e366fc84a2cf4036045b23f5826c5c69bb8560c75d9028c669`；DTB 126623 B，SHA-256 `a631c225300cd636eb76ff2114a75dda9cdcc43a1e0113b3c97092c7abc55d6c`；`dtc` diff 仅新增 `max-reason = <0x04>;`。空重打与 `boot-dp` 逐字节一致；kernel、ramdisk SHA 与 `boot-dp` 一致；解包候选校验参数/内核/ramdisk/新 DTB 一致。证据在 `Recheck/Ramoops/build.log`、`dtb.diff`、`candidate.dtb`、`boot-rp01.img`。
- Gemini 复核：同意，回复“可刷”。
- 约 06:27 fastboot 核验：`current-slot: a`、`unlocked: yes`、`product: spinel`、`serialno: TB371FC-UNIT-A`、`battery-voltage: 4368`、`battery-soc-ok: yes`、`partition-size:boot_a: 0x6000000`、`is-userspace: no`。只刷 `boot_a`，写入成功。
- 首次启动成功：`boot_completed=1`，`max_reason=4`，DT 属性 `00 00 00 04`，dmesg 无解析报错且正常注册 pstore/ramoops，Wi-Fi 三项仍 true；root 回读 `boot_a` 前 31657984 B SHA = `629f0ab8…` 与候选一致。日志 `Recheck/Ramoops/post-boot-01.txt`。
- 正常 `adb reboot` 后：`/sys/fs/pstore` 已挂载（`none /sys/fs/pstore pstore rw,seclabel,nosuid,nodev,noexec,relatime 0 0`）但为空，无 `dmesg-ramoops-0`，`console-ramoops` 也为空；`max_reason` 仍为 4；Wi-Fi 与系统正常。日志 `Recheck/Ramoops/after-controlled-reboot.txt`。
- 结论：`max-reason=2` 只是有序重启不写的直接原因之一；即使 `max-reason=4` 生效，本机 ramoops 保留内存跨重启未保留（bootloader 清零或未保留），单靠 DT `max-reason` 无法取得 #43 所需日志。按 Gemini 复核约定不在同一路径继续叠 DT 变量。
- 回退：fastboot 重刷 `boot-dp.img`（SHA 核对 `ab22a4b2…`），启动成功；`max_reason=2`、DT 中无 `max-reason`、`boot_a` 回读 SHA = `ab22a4b2…`；Wi-Fi 三项 true，电量 99%。日志 `Recheck/Ramoops/after-rollback.txt`。
- 未在设备留下任何脚本、属性或候选镜像；`Recheck/Ramoops/boot-rp01.img` 仅作离线证据保存。

## 4b. #32 磁吸键盘（17EF:6175）修复（已刷 boot_a，冷启动验证）

- 现象与根因：当前 DP 内核把 `0003-pogo-detach.patch` 同时套到 `17EF:6175` 和 `17EF:6127`；本机 6175 键盘挂在 I2C `13-0060` 并正常枚举 HID（17EF:6175 的 Touchpad/Keyboard/Consumer 三个输入节点已创建），但启动时 `tb371fc pogo report id=0x06 status=0x00 online=0` 两次后执行 `pogo KB disconnected (input unregistered)`，把输入节点全部注销。参考 4.19 原厂 `i2c-hid-core.c` 只对 `PID 0x6127` 处理该报告；6175 保持主线行为时（12-05 doc 55）键盘/触控板可用。
- 最小修正：`drivers/hid/i2c-hid/i2c-hid-core.c` 中仅把拦截条件收窄回 `product == 0x6127`（去掉 `|| 0x6175`）。产品补丁 `aosp17/kernel/unified/0003-pogo-detach.patch` 已同步这行（未提交）。
- 离线模块：隔离 overlay 构建 `i2c-hid-kb01.ko`（32736 B，SHA-256 `92b6fc3f5162ed1f83a019b5cb66e8f5c09cb966c1d3ba55668ef06035937664`），vermagic 与在机内核一致；原件 `i2c-hid.ko` SHA `6ef594e0…`。
- 先做无刷机热替换验证（`rmmod i2c_hid_of i2c_hid` → `insmod` 新模块 + 原 `i2c-hid-of.ko`）：三个输入设备重新出现（event7/8/9），InputReader 显示 `Enabled: true`，无断开日志。日志 `Recheck/Kbd/hotswap-01.txt`。
- 持久候选 `boot-kb01.img`：31657984 B，SHA-256 `12738a6650a52f4bfed2372624ce18945de3102bd649a99b3de47a13682147bd`；只替换 ramdisk 内 `lib/modules/i2c-hid.ko` 一个条目（196 个 cpio 条目其余不变，元数据不变），kernel/dtb 与 `boot-dp` 相同；空重打等于 `boot-dp`。`Recheck/Kbd/build.log`、`boot-kb01.img`、`i2c-hid-kb01.ko`、`i2c-hid-of.ko`。
- 实机：fastboot 核验（A 槽、unlocked、battery 99%）后只刷 `boot_a` 并启动；冷启动 dmesg 无 pogo 断开日志，Touchpad/Keyboard/Consumer 三节点注册（event5/6/7），InputReader 三设备 `Enabled: true`；`boot_a` 回读 SHA = `12738a66…`；Wi‑Fi 三项 true；电量 99%。日志 `Recheck/Kbd/post-boot-kb01.txt`。临时推到 `/data/local/tmp` 的模块文件已清理。
- 待机主确认：实际按键、触控板、磁吸分离/再吸附（注意：本修复只收窄 6127 专用 detach 逻辑；6175 分离/重连表现需实测）。确认后提交补丁。

## 4c. #47 横屏下拉注入触摸实机复测（07:10 左右）

- 设备当时已解锁、Launcher 在前台。临时设 `accelerometer_rotation=0`、`user_rotation=1`（`DisplayFrames w=2944 h=1840 r=1`），用 `input swipe` 注入触摸：
  - 左上 (120,20)→(120,900)：`mCurrentFocus` 从 Launcher 变为 `NotificationShade`，日志出现 `SceneContainerUserInputStart`、`Scene transition updated: gone → shade`、`Scene changed: gone → shade, reason: user interaction`、`IdleSceneEnteredComposition(scene=shade)`。
  - 右上 (2800,20)→(2800,900)：同样成功展开。
  - 左上 (120,2)、右上 (2820,2) 极边缘 y=2 也均成功展开。
- 旧 `PhoneStatusBarView: onTouch: No touch handler provided; eating gesture` 警告仍出现，但未阻止 Shade 展开，进一步证明它只是旧路径预期日志、不是根因。
- 结论：当前干净启动（无扩展坞/外接屏）下横屏左右顶部均可下拉，**未复现 #47**；结合交接“发生在 DP 测试之后”，故障更像依赖外接屏/扩展坞插拔后的 SystemUI 状态（displayId/LayerStack/场景状态），需接坞或复现后状态再抓。原始日志 `Recheck/Shade/live-landscape-r1.txt`。测试后已恢复 `accelerometer_rotation=1`、`user_rotation=0` 并收起通知栏。

## 4d. 其他无人推进项（07:25–07:40 只读核对）

- **#32 补丁已本地提交**：`224daabf4 a17: limit pogo detach report handling to 17ef:6127 keyboard`（只提交 `aosp17/kernel/unified/0003-pogo-detach.patch`，其他三个未提交文件未动；未 push）。
- **#39 Kconfig 高价值项**（`Recheck/Kconfig/high-value-config.txt`）：在机未开 `CONFIG_MODULE_SIG`、`CONFIG_BT_LE`、`CONFIG_ZRAM_WRITEBACK`、`CONFIG_ZRAM_MULTI_COMP`、`CONFIG_DM_SNAPSHOT`、`CONFIG_THERMAL_NETLINK`、`CONFIG_PSTORE_PMSG`、`CONFIG_DM_VERITY_FEC`；已开 `CONFIG_DM_VERITY=y`、`CONFIG_DM_DEFAULT_KEY=y`、`CONFIG_ZRAM=y`、`CONFIG_ZSMALLOC=y`、`CONFIG_CRYPTO_LZO=y`、`CONFIG_CRYPTO_ZSTD=m`、`CONFIG_LZ4_COMPRESS=y`、`CONFIG_EXFAT_FS=y`、`CONFIG_EXFAT_DEFAULT_IOCHARSET="utf8"`。未改配置。
- **#40 运行态只读盘点**（`Recheck/Runtime/runtime-scan-01.txt`）：`dumpsys -l` 300 个服务；运行中 HAL 进程 19 个，均为 `android.hardware.*-service.tb371fc/*-service.default` 原生 AIDL 命名（keymint/boot/hwc3/allocator/health/sensors/wifi/bluetooth/lights/power/media.c2/thermal/usb.gadget/usb/audio/audio.effect/fingerprint/camera/gatekeeper）。`lshal` 显示 HIDL binderized 0 项、无已返回 passthrough 表（未做逐库 maps 审计）。
- **#45 Virtual A/B 只读**：`ro.virtual_ab.enabled` 等属性为空，`CONFIG_DM_SNAPSHOT`/`CONFIG_DM_VERITY_FEC` 未开，`/metadata/ota/state` 为 0 字节、`/metadata/ota/snapshots` 为空，`update_engine` 服务在跑；`/system/bin/bootctl`、`update_engine_client` 存在。结论：未启用 Virtual A/B 快照能力，不实机切槽/OTA。
- **#24 DRM**：`service list`/`dumpsys` 无 `drm`/`media.drm` 服务，`pm list packages | grep -i 'drm|widevine'` 为空 → 无 Widevine/DRM 能力（HDR10+/加密流无法验证，维持挂起）。
- **#30 exFAT**：内核 `CONFIG_EXFAT_FS=y` + utf8，`fsck.exfat`/`mkfs.exfat` 已存在（专用测试卡仍未验）。
- **#16 高刷入口**：`TB371FCSettings` RRO 启用，`config_show_smooth_display=true`，`Settings.System peak_refresh_rate=144.0`，显示 `supportedModes` 含 144/120/60（72 非 supportedMode）；入口/切换仍待 UI 实测确认。
- **#33 直连 USB**：`/sys/class/udc/a600000.usb/current_speed` = `high-speed`、`state` = `configured`（仍为 USB 2.0 路径，未做线材交叉）。
- **#47 复测**：见 4c；正常状态未复现，等接坞/外接屏状态复现。

## 4e. 接坞/磁吸合盖花屏现场（07:48–07:58 归档，boot 5c5d3b36 同一启动）

- 无线 ADB 经 mDNS（已配对 TLS）可连；PC 线过坞未枚举 USB 设备，PC 端无新设备。
- 接坞+HDMI（未额外改动）：`/sys/class/typec/port0` data_role=host、power_role=sink，partner=ama（支持 PD）；`HDMI 屏幕` 枚举 2560×1440@59.97，`card0-DP-1` connected/enabled；电量 83%、充电中、Max charging 12 V / 1.58 A；`ls /sys/bus/usb/devices` 只有 `usb1/usb2` 两个根 Hub（无下游，**#02 复现**）。
- 接坞瞬间约 13250 s：`dwc3 a600000.usb: request ... was not queued to ep0out` → `qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out` → `gcc_usb3_prim_phy_pipe_clk already disabled`（栈 `dp_altmode_work → typec_altmode_enter → ps5169_retimer_set → qmp_combo_typec_mux_set`）；同一启动 14114.680 s 又有 `WARNING clk_core_unprepare`（栈 `tcpm_snk_attach → typec_set_mode → ps5169 → qmp_combo_typec_mux_set → clk_unprepare`，`already unprepared`）；14108.582 `dwc3: failed to enable ep0out`。**#04/#03 现场复现**，日志在 `Recheck/DockLive/`。
- 坞+HDMI 连着时注入横屏下拉（r=1，2944×1840）：左上、右上贴边 y=2 均成功展开 Shade（gone→shade），本次未复现 #47；日志 `Recheck/DockLive/shade-dock.txt`。
- 霍尔合盖：当前 A17 产品 init 无 `tb371fc-hall-lid` 服务；手动以 root 启动设备残留旧二进制 `/data/misc/tb371fc-hall-lid`（PID 5368，TB371FC_HALL_INVERT=1）后创建了 `TB371FC Hall Lid Switch`（input10），InputReader Enabled=true。**合盖后约 13947.76 s**：NVT touch suspend → `PM: suspend entry (s2idle)`；13952.74 `PM: Pending Wakeup Sources: fp_wakesrc` / `Some devices failed to suspend`；13959.79 `[drm:msm_dp_ctrl_link_train_1_2] *ERROR* link training #1 on phy 0 failed. ret=-110`、`link training on sink failed`；13961.6 resume、DSI PHY 重新 enable、`TB371FC_SNAP` 抓取；随后用户看到**花屏**。花屏与“带坞外接屏时合盖息屏/唤醒”强相关，属于 DP/DSI 休眠恢复缺陷，需另案在 msm DP/DSI 休眠恢复路径修复；不得把霍尔进程直接固化而不处理此交互。旧进程/二进制不持久（重启即消），未刷任何 vendor/系统分区。
- 花屏后设备无线 ping/mDNS 失联，PC USB 无枚举；`Recheck/Garble/garble-01.txt`、`garble-02.txt`、`garble-03.txt` 为花屏现场；`recover-toggle` 未执行（失联）。

## 4f. #47 新突破：外接屏弹窗 `SystemUIDialog`（11:07 归档）

- 重启 `72cc937b…` 后，拔坞仅内屏、横屏 r=1（2944×1840）、真实手指左/右下拉均正常（机主确认“通知栏正常”；`Recheck/Shade/live2/logcat.txt` 有 `SceneContainerUserInputStart → gone→shade → IdleSceneEnteredComposition(shade)`）。
- 再接坞/HDMI 后：`mCurrentFocus=Window{ea2e9fa u0 SystemUIDialog}`，`package=com.android.systemui`，`ty=STATUS_BAR_SUB_PANEL`，`fillxfill`、`isVisible=true`、`DIM_BEHIND`；uiautomator 文本为「连接到外接显示屏 / 不再询问 / 镜像 / 取消」。来源为 AOSP SystemUI `com.android.systemui.display.ui.view.ExternalDisplayConnectionDialog`（`connected_display_dialog_title`）。该全屏模态框盖在 StatusBar 上、抢焦点时通知栏无法下拉（直接原因）。
- 点击“取消”关闭弹窗后焦点回到 Launcher；但外屏仍 connected/enabled 时，注入触摸左上/右上/贴边 y=2 下拉仍不能展开 Shade：日志 `SceneContainerUserInputStart → User interaction finished on: gone → UserInputEnd`，没有 `gone→shade` 转场（`Recheck/Shade/dialog-dismiss-test.txt`、`shade-after-dialog.txt`、`window-now.txt`、`dialog-text.txt`）。说明除模态弹窗外，外屏激活状态下内屏 Shade 手势/显示策略还有问题（相关源码：`shade/display/StatusBarTouchShadeDisplayPolicy.kt`、`AnyExternalShadeDisplayPolicy.kt`）。
- 原 #47 “外屏已断开、仅内屏仍拉不下”可能为该外接屏弹窗/外屏显示策略状态在断开后未清理。待机主实测：①保持坞+HDMI，点掉弹窗后真手指下拉是否恢复；②不点弹窗直接拔 HDMI/坞，看弹窗是否残留并阻挡。
- 本轮现场：garble 重启后 `ro.boot.bootreason=reboot`、`/sys/fs/pstore` 空；当前 USB/无线 ADB 均可连（无线端口随 mDNS 变化，脚本动态发现）。

## 4g. #47 根因链补全：Cursor 状态 + Touch 状态双 StatusBar 前台窗口（11:14 归档）

- 机主复测：拔掉坞后仍不能下拉；重连后点弹窗“取消”仍不行。
- 失联时实机（同一 boot `72cc937b…`，坞+HDMI 连接但 HDMI `state OFF`、DP-1 connected/enabled，横屏 r=1，Launcher 前台、无弹窗）：
  - `input swipe/touchscreen swipe 120 2→800` 失败；`cmd statusbar expand-notifications` 成功（可展开）→ 问题在触摸转交路径，不在 Shade 本体/策略目标（`cmd statusbar shade_display_override status` 显示唯一 display 0，Shade window 在 display 0，policy=`status_bar_latest_touch`；global 设置 `shade_display_awareness=status_bar_latest_touch`）。
  - 失败窗口日志：`InputManagerService: transferTouch` → `InputDispatcher: Two or more foreground windows: 635ca1c StatusBar and 635ca1c StatusBar` → `No touch state or no touched foreground window on display 0` → `Could not find a source window in transferTouchOnDisplay` → `WindowManager: Could not transfer touch to the status bar`（`Recheck/Shade/diag-swipe-logcat*.txt`）。
  - `dumpsys input` 实况：`TouchStatesByDisplay[0].TouchedWindows[0]=635ca1c StatusBar FOREGROUND|SPLIT`；`CursorStatesByDisplay[0].TouchedWindows[0]=635ca1c StatusBar FOREGROUND`，来源 `DeviceId(8)` = `hid-over-i2c 17EF:6175 Keyboard`（`Sources: KEYBOARD | MOUSE | TOUCHPAD`，Touchpad Input Mapper `Is hovering: 1`，`hoveringPointers=[Pointer(id=0,FINGER) at (1840,1608.8)]`，经显示 ROT_270 落在状态栏顶部边缘）。即 POGO 键盘/触控板设备 8 的悬停指针让 Cursor 状态也命中 StatusBar。
- 代码位置（本地 AOSP17 树）：`frameworks/base/services/core/java/com/android/server/wm/DisplayPolicy.java:2604 mStatusBar.transferTouch()`；`frameworks/native/services/inputflinger/dispatcher/InputDispatcher.cpp:6521-6535 findTouchedForegroundWindow()` 对同一 display 同时遍历 TouchState 与 CursorState，看到两个 FOREGROUND 窗口即返回空；`InputDispatcher.cpp:6546+ transferTouchOnDisplay()`。原生修复方向：CursorState 的 hover-only 记录不应与 TouchState 竞争 foreground 源窗口（InputDispatcher），或避免触控板悬停指针把 StatusBar 记入 CursorState。涉及 native inputflinger/system 镜像，需专项授权；E2E 未改 SystemUI/InputDispatcher。
- 现象时好时坏：`cmd statusbar expand-notifications` 或某些 collapse/transient 状态变化后再次注入 swipe 可成功（`diag-now-check.txt`、`diag-mouse-hover.txt`、`diag-cause-no-touchpad.txt` 里出现过成功），与 `DisplayPolicy.showTransient` 是否走 `transferTouch` 分支及 CursorState 残留有关；并非已修复。
- 现场补充：`Recheck/Shade/broken-state-1.txt`、`diag-cursorstate.txt`、`diag-touchstate.txt`、`diag-statusbar-dup.txt`、`window-now.txt`、`dialog-text.txt`。

## 4h. #47 移动光标后的反判据与干净重启验证（11:22–11:26 归档）

- 机主用触控板移动光标后：`CursorStatesByDisplay[0]` 出现 `DeviceId(10)` hover 在 Launcher `(965.52,1450.85)`，但旧的 `DeviceId(8)` 已不在 `dumpsys input` 设备列表里（重载 i2c-hid 后旧设备已移除），其 hover 仍残留在 StatusBar `(1840,1608.8)` 且仍为 FOREGROUND。随后 swipe 日志仍报 `Two or more foreground windows: 635ca1c StatusBar and 635ca1c StatusBar`、`Could not transfer touch to the status bar`，但该次 `SceneFramework` 仍经另一分支完成 `gone→shade`（时好时坏）。→ 佐证 Gemini 反判据：除 InputDispatcher 把 cursor-hover 与 touch 前景混算外，还存在已移除输入设备的 stale cursor-state 残留未清。
- 重启清除残留：`boot_id=90e7532e-e6ac-4020-be73-12f923d8d648`，uptime≈30 s，`sys.boot_completed=1`；`CursorStatesByDisplay: <no displays touched by cursor>`；设备含 `Device 8: hid-over-i2c 17EF:6175 Keyboard`；`card0-DP-1=connected/enabled=disabled`、竖屏 r=0、锁屏。电量 89%、充电中（12 V、4385 mV、21.3°C）。
- 机主解锁横屏后按顺序测三组均正常（“三个都测试了 好了”）：干净首测、触控板移动光标后、以及后续对照；不再卡下拉。记录 `Recheck/Shade/after-cursor-move.txt`、`after-reboot-clean.txt`。
- 结论：#47 为“外接屏弹窗/外接屏状态 + InputDispatcher Cursor 状态（活触控板 hover 在 StatusBar，或设备移除后的 stale hover）与 Touch 状态重复命中 StatusBar 导致 transferTouch 被拒”的状态触发缺陷；重启恢复正常，但根因未在源码修复。原生修复需动 inputflinger（同一 window handle 未去重、cursor-hover 不应作为 transferTouch 竞争源；以及设备移除未清 cursor hover），属 framework/系统库，需机主专项授权；外围规避：接坞/HDMI 先处理或关闭“连接到外接显示屏”弹窗，键盘/触控板重连后避免光标停在顶边并必要时重启。

## 5. 仍需推进 / 卡点

1. #47：正常状态未复现（见 4c）。需在 DP/外接屏插拔后复现时抓同一手势的 `SceneContainer` 状态与 `NotificationShade` 的 `displayId/layerStack/visible`；本班未改 SystemUI。
2. #04 / #03 / #02 / #05：都需要扩展坞或线缆插拔在场；未刷上一班的 DWC3 EP01 与 QMP 离线候选，也未叠加两份补丁。
3. #43：`max-reason` 路线已验证无收益并回退。若要继续拿重启前日志，应另行评估真正跨重启持久的通道（例如 pstore/blk 类方案需要内核配置/专用分区与专项授权），不要在本路径继续加 DT 属性。
