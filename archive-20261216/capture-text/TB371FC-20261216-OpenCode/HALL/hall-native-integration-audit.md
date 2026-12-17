# #HALL 正式原生集成位置与证据缺口审计

- 时间：2026-12-16（OpenCode-1216-A，接班号 78）
- 类型：纯离线源码/配置核对；未操作设备、未启动旧霍尔进程、未复制二进制到 `/data`、未带坞合盖/息屏、未改源码或产品树。
- 证据：`D:/capture/TB371FC-20261216-OpenCode/HALL/hall-lid-status.md`、`Recheck/Hall/`；仓库 `tools/sensors/tb371fc_hall_lid.c`、`docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-CPUFREQ-VERIFIED.md`、`tools/sensors/verify-unified-full.sh`；产品 `aosp17/device/lenovo/tb371fc/{device.mk,rootdir/init.tb371fc.rc}`、`aosp17/vendor/lenovo/tb371fc/Android.bp`；当前干净内核配置 `out/.config`。

## 1. 当前产品/内核事实

- **内核配置**：当前 clean 构建 `.config` 中 `CONFIG_INPUT_EVDEV=y`、`CONFIG_INPUT_UINPUT=y`，即驱动/输入桥所需的 uinput 能力已在，不需要新的内核补丁即可由用户态创建 `EV_SW/SW_LID` 设备。
- **硬件与 SLPI 路径**：霍尔器件为 SLPI/SSC 管理的 ROHM `bu52053nvx`（同时有 `bu52053nvx Hall Effect Sensor Wakeup` 与 Non-wakeup 两项，`qti.sensor.hall_effect` type `33171002`）；旧文档记录 GPIO175/GPIO158 为 `egpio`，由 SLPI/SSC 独占，AP 侧 `gpio-keys` 不能直接接管。App/框架侧看到的是 sensors HAL 暴露的 `qti.sensor.hall_effect`，不是 Linux input 设备。
- **当前 A17 产品集成形态**：`device.mk` 选择 `android.hardware.sensors-service.multihal`（原生 AIDL multi-HAL），并打包 proprietary `sensors.qti`（`/vendor/bin/sensors.qti`）与 `sensors.ssc` 库；`init.tb371fc.rc` 没有 `vendor.tb371fc_hall_lid` 服务，`/vendor/bin/tb371fc-hall-lid` 不在当前产品；当前正常启动只有 sensorservice 中的 `bu52053nvx` 传感器，没有 `TB371FC Hall Lid Switch` 输入设备。
- **旧实现来源**：`tools/sensors/tb371fc_hall_lid.c` 是 12-06 的 ARM64 Bionic PIE 源码（旧 A16/旧 vendor 验证）：动态绑定 `libandroid.so` 的 `ASensorManager`/`ASensorEventQueue`，订阅 `qti.sensor.hall_effect`（或名称含 `bu52053`），打开 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`，用 `TB371FC_HALL_INVERT` 把原始值 `1=开盖 / 0=合盖` 转成 `SW_LID=0/1`。12-06 证据记录：A16 上开盖 `SW_LID=0`、合盖 `SW_LID=1`、Android `LID_BEHAVIOR_SLEEP` 生效，且 41 传感器正常；这是历史 A16 验证，不是当前 A17 产品能力。
- **当前 A17 危险耦合**：在 A17 带坞+HDMI 时手动启动残留 `/data/misc/tb371fc-hall-lid` 后合盖会触发 NVT suspend / s2idle 被 `fp_wakesrc` 中断 / DP link training `-110` / DSI 重建花屏（`Garble/`）。因此当前禁止用旧 `/data/misc` 进程做任何合盖验证，也不能把旧二进制复制进产品。

## 2. 正式原生集成方案（离线评估）

| 方案 | 可行性/边界 |
|---|---|
| A. 产品化轻量 vendor 传感器→标准 `SW_LID` 桥服务 | 可作为近期可复现路径：把 `tb371fc_hall_lid.c` 从旧 `/data/misc` 部署改为产品源码构建的 vendor 可执行（正式模块名/路径、init 服务、sepolicy 域、权限仅 `uinput` 与传感器订阅），由 sensors HAL 已暴露的 `qti.sensor.hall_effect` 订阅事件，再通过内核现有 `uinput` 注入标准 `EV_SW/SW_LID`，交给 Android InputReader/LidBehavior 原生处理。无需改闭源 `sensors.qti`/`sensors.ssc`，也不争抢 SLPI 的 GPIO。仍是用户态桥，不是最理想的“内核原生输入设备”，但在当前闭源 SLPI HAL 约束下改动面最小、可复现、无需启用旧 `/data/misc` 残留服务。必须等 #04/DP/DSI 恢复安全条件后再上机验证，且先无坞测试。 |
| B. 直接修改 vendor `sensors.qti`/`sensors.ssc` 让 HAL 输出 input 事件 | 不可行：封闭二进制/缺少源码与稳定 ABI，不能修改、无法同源冷编；并入闭源 HAL 也不符合可移植目标。 |
| C. AP 侧内核 GPIO 输入驱动直接读取霍尔 | 当前不可行：GPIO175/GPIO158 为 SLPI/SSC `egpio`，AP 侧不能直接 claim；改变归属会动到 41 路传感器的 SLPI registry/设备树，风险过大，需专门器件资料与完整回归，不在 #HALL 小改范围。 |
| D. 继续使用旧 `/data/misc` 残留服务 | 禁止：不是产品集成，依赖用户数据目录，旧服务在 A17 上已被证实在带坞休眠路径触发花屏；不能作为修复或缓解。 |

**建议**：保留方案 A 作为正式产品化方向；本轮不落地代码/不生成 vendor 镜像，因为前置门禁 #04/#36（DP/DSI 失败回滚与带坞休眠）尚未真机安全验证，且 #HALL 的关键验收（无坞开盖/合盖、抖动、键盘分离/重连、唤醒、再单独带坞）必须有人在安全现场；在此之前 #HALL 继续挂起，保持无旧服务运行。

## 3. 正式集成验收前置清单（未来）

1. 产品源码构建 ARM64 PIE（移除旧 `/data/misc` 拷贝路径，不依赖旧二进制），init 服务/权限/SELinux 标签符合产品域；不写 `/data/misc`。
2. 无坞首测：确认仅有一个 `TB371FC Hall Lid Switch`，开盖 `SW_LID=0`/合盖 `SW_LID=1` 极性正确；开关盖抖动不产生重复/翻转事件；键盘三输入节点与 41 项传感器仍在；不自动合盖带坞测试。
3. 在 #04/#36 修复并可安全回退后，才单独评估带坞+HDMI 场景；任何花屏/失联立即停止并保留现场。
4. 不用旧 `/data/misc` 进程做临时规避，不通过脚本常驻保活，不为通过测试改 DP/QMP/供电阈值。

## 4. 隔离候选静态复核（保留状态）

本轮同时只做完整性哈希复核（未重编、未重复交付），结果写入 `D:/capture/TB371FC-20261216-OpenCode/isolated-candidates-recheck.txt`：
- #36 `dp-ctrl-retrain-rollback.patch` / `dp_ctrl.o.candidate`：匹配历史 SHA-256；
- #03 `dwc3-ep0-diagnostic.patch` / `gadget.o.candidate`：匹配；
- #10 `pps-skip-hw-when-disabled.patch` / `tb371fc_smb1396_pps.ko.candidate`：匹配；
- #01 `boot-lpm02.img`：匹配 `75fe5ff...`；
- #MEDIA32 `system-media32.img`：匹配 `c1861cbf...`；
- 既有 `PPS-Feedback01/pps-feedback.patch`：匹配 `48ddfb...`。
以上候选均未刷入、未上机；本轮无设备操作。

## 5. 交付
- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/HALL/hall-native-integration-audit.md`，已同步 hub；#HALL 保持挂起，待 #04/#36 安全条件与正式原生集成实现评审。
