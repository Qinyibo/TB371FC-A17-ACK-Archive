# MEDIA32 · `gralloc-mapper is missing` / 32 位 mediaserver SIGABRT 离线与现场核对

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 17）；设备只读现场读取（无线 ADB，未 root、未改文件、未重启、未刷写）
- 现象：`mediaserver` 在 NuPlayer/Codec2 软件解码启动阶段 SIGABRT，`Abort message: 'gralloc-mapper is missing'`；系统随后由 init 自动拉起新的 `mediaserver`，但同一路径再次触发时会重复崩溃。
- 证据文件：
  - 原始崩溃日志（本轮只读现场复核，设备时间 2026-12-15 16:21 与 17:14 两次）：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/live-crash-20261215.txt`
  - 只读现场事实：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/live-facts.txt`
  - 既有实验记录：`D:/capture/TB371FC-20261215-P0/p0crash.log`、`D:/capture/TB371FC-20261215-P0/P1V05/store-02.log`、`D:/capture/TB371FC-20261215-P0/p0findings.md`
  - A16 离线证据（仅历史对照，不是当前 A17 结论）：`D:/capture/TB371FC-A16-PD-OFFLINE/evidence/los23/local-test-074-minigbm/`
  - 源码：`/mnt/aosp17/aosp17-qpr2-work`（A17 QPR2 工作树；未改动）与产品产品设备树 `aosp17/device/lenovo/tb371fc/`

## 1. 现场事实（A17 QPR2，同机 A 槽）

| 检查项 | 实测 |
|---|---|
| 设备构建 | `lenovo/tb371fc/tb371fc:DEV/CP4A.261205.010/eng:userdebug/test-keys`，`ro.boot.slot_suffix=_a` |
| App ABI 属性 | `ro.product.cpu.abilist=arm64-v8a`；`ro.product.cpu.abilist32` 为空 |
| `/system/bin/mediaserver` | 存在，19496 B，ELF 头 `7f 45 4c 46 01` = **ELFCLASS32** |
| `/system/bin/mediaserver64` | **不存在**（`ls` 返回 EINVAL / 无该文件） |
| `/system/lib/libcodec2_vndk.so`、`libui.so`、`libstagefright_foundation.so` | 32 位系统库存在（崩溃栈也落在 `/system/lib/...`） |
| `/vendor/lib/hw/mapper.minigbm.so` | **不存在** |
| `/vendor/lib64/hw/mapper.minigbm.so` | 存在，170352 B，ELF 头 `7f 45 4c 46 02` = ELFCLASS64 |
| `/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm` | 存在，52688 B（64 位 vendor 服务） |
| VINTF 声明 | `/vendor/etc/vintf/manifest/mapper.minigbm.xml` 声明 `<hal format="native"><name>mapper</name><fqname>@5.0/minigbm</fqname></hal>`；`allocator.xml` 声明 allocator IAllocator/default |
| linker namespace | `/linkerconfig/ld.config.txt` 的 `namespace.sphal`（isolated=true）搜索路径为 `/odm/${LIB}`、`/vendor/${LIB}`、`/vendor/${LIB}/egl`、`/vendor/${LIB}/hw`；对 32 位进程 `${LIB}`=lib，只找 `/vendor/lib/hw`，因此找不到只有 64 位版本的 `mapper.minigbm.so` |
| 进程状态 | 当前 `ps` 有 `mediaserver`（restart 后 6197）；崩溃日志显示 `NPDecoder-CL` 线程 `Fatal signal 6 (SIGABRT)`、`Cmdline: /system/bin/mediaserver`、`Abort message: gralloc-mapper is missing`，栈顶在 `/system/lib/libcodec2_vndk.so` 的 `C2AllocatorGralloc::Impl::newGraphicAllocation` |
| 复现性 | 设备当前 boot 在 16:21:39 与 17:14:24 两次由播放路径触发同一 SIGABRT；离线 `P1V05/store-02.log` 也在 HEVC 1080p 测试 create 成功后的分配步骤出现同一 abort |

## 2. 根因链（已证实部分）

1. AOSP 17 `frameworks/av/media/mediaserver/Android.bp` 对 `mediaserver` 默认 `compile_multilib: "prefer32"`（注释明确：为省内存在混合 32/64 位设备上默认 32 位；只有 `TARGET_DYNAMIC_64_32_MEDIASERVER` 为 true 才改为 32/64 both + suffix，或 64-bit-only lunch target 才例外）。
2. 本产品 `BoardConfig.mk:9-11` 明确写 "Mesa and the mapper are arm64 only. Advertise only runnable app ABIs."，设置 `TARGET_SUPPORTS_32_BIT_APPS := false`；但 `device/generic/arm64/BoardConfig.mk` 仍设置 `TARGET_2ND_ARCH := arm`，所以系统侧仍构建 32 位库并构建了 32 位 `mediaserver`；未设置 `TARGET_DYNAMIC_64_32_MEDIASERVER`，也没有 `mediaserver64`。`TARGET_SUPPORTS_32_BIT_APPS := false` 只把 App ABI 列表去掉 32 位，**并不会移除原生 32 位系统进程**。
3. 产品 `device.mk:51-55` 设置 minigbm platform=msm，并把 `mapper.minigbm:64` 加入 `PRODUCT_PACKAGES`（显式 `:64`，只安装 arm64 变体）；`device.mk:135-140` 同样 `gralloc.minigbm:64`。`/system/bin` 没有任何 `mediaserver64`，vendor 没有 `/vendor/lib/hw/mapper.minigbm.so`，仅有 64 位版本。
4. 32 位 `mediaserver` 的软件解码缓冲路径（`NPDecoder-CL`/`libcodec2_vndk` 的 `C2AllocatorGralloc::newGraphicAllocation`）构造 `GraphicBufferMapper`；`frameworks/native/libs/ui/GraphicBufferMapper.cpp:88` 在 Gralloc5/4/3/2 mapper 均未加载时 `LOG_ALWAYS_FATAL("gralloc-mapper is missing")`。32 位进程只能从 sphal namespace 的 `/vendor/lib/hw` 查库，而该目录没有 `mapper.minigbm.so`；64 位 SurfaceFlinger 等能加载 `/vendor/lib64/hw/mapper.minigbm.so`，所以只在 mediasever 软件路径暴露。
5. 这不是缺某个符号或某次偶发 OOM：vtable/进程 ABI 错配，32 位进程不可能加载 64 位 ELF（header `02` vs `01`）；单个 64 位解码成功（如 C2 v4l2 hardware Venus 测试）不能覆盖 mediasever 的 32 位路径。

## 3. 是否确有合法 32 位消费者

- 有：AOSP 自带的 `/system/bin/mediaserver` 就是 32 位系统进程；其 NuPlayer/Codec2 软件解码路径 `C2AllocatorGralloc` 需要 mapper。当前崩溃栈 `Executable/Cmdline: /system/bin/mediaserver`、`/system/lib/libcodec2_vndk.so` 已直接证明这个消费者实际在运行并崩溃。
- 32 位 app 不在支持列表（`abilist32` 空）不等于原生系统进程全部 64 位；当前产品把“app 64-bit-only”和“native 库 64-bit-only”混在一起。
- 因此不能以“没有 32 位消费者”或“64 位 SurfaceFlinger 正常”结案；也不能无脑塞一个来源不明/ABI 不匹配的 32 位私有库了事。

## 4. 候选修复路径（本轮未改任何产品文件、未编译、未刷写）

| 方案 | 层级/影响 | 优点 | 风险/前提 |
|---|---|---|---|
| A. 产品配置启用 AOSP 动态 64/32 mediaserver：`TARGET_DYNAMIC_64_32_MEDIASERVER := true`（按 AOSP `Android.bp` 的条件生成 `mediaserver32/64` + `mediaserver_dynamic.rc`、`mediaserver.zygote64_32.rc`、`mediaserver.zygote64.rc`；`generic/Android.bp:1152` 也需 `mediaserver` 选择逻辑）。 | 产品 BoardConfig/product 配置 + **system 镜像**（mediaserver 在 system） | 符合 AOSP 原生路径；让 32 位/64 位都能在对应产品 ABI 下运行；从源头解决 mismatch。 | 需要配置正确选择 ro.zygote/rc；改变 system_a，当前 V3.8 刷写范围只有 boot_a/vendor_a，需另行授权/阶段；必须真机回归软件解码/录制/直播/媒体扫描与 64 位兼容。 |
| B. 若确实要保留 32 位 mediaserver：同时在 vendor 提供 32 位 `mapper.minigbm`（移除 `:64` 或显式包含 32 位）及其 32 位依赖（libminigbm_gralloc、libgralloctypes 等）到 `/vendor/lib/hw`、`/vendor/lib`，让 sphal 32 位命名空间能解析。 | vendor 镜像（理论上在 V3.8 允许的 vendor_a 范围内，但仍需专项构建与审核） | 可能不需改 system；直接补齐 32 位 consumer 所需 ABI。 | V3.8 明确要求先核实合法 32 位消费者与 ABI（已核实 mediaserver32）；仍需验证 32 位 minigbm 编译器/驱动完整、ELF 依赖、VINTF/sepolicy、vendor 大小（BoardConfig 580 MB 分区限制）及不破坏 64 位路径；不是“无脑补库”。 |
| C. 仅改 `frameworks/av/media/mediaserver/Android.bp` 注释掉 prefer32 强制 64 位 | 上游 framework/system 全局源 | 最直接单点，但违反“不改上游 framework/全局源”约束；仍是 system 镜像变更。 | 需专项授权，且应评估 AOSP 后续升级；难度高于 A。 |
| D. 禁用软件 mediaserver 或强制改走 64 位 C2 服务 | 行为变更/绕过 | 不可接受 | V3.8 明令禁止靠禁用服务或用 64 位成功覆盖；会破坏依赖软件解码的 app/格式。 |

## 5. 下一步（不改产品、不刷机）

1. 在隔离工作区评估 A 方案：确认 `TARGET_DYNAMIC_64_32_MEDIASERVER` 在 A17 的 init/zygote rc 选择条件（`mediaserver_dynamic.rc` 导入 `mediaserver.${ro.zygote}.rc`）与 `generic/Android.bp` 的模块选择；准备静态 diff 和测试矩阵，不写入正式产品树。
2. 在隔离工作区评估 B 方案：尝试编译 32 位 `mapper.minigbm` 及依赖（只做编译/ELF 检查，不推送、不刷 vendor），确认能否在不违反极简原生原则下补齐；记录 vendor 大小增量。
3. 真机验证（需授权后的 system/vendor 变更 + 机主在场或安全自动）：优先静默无隐私测试（本地合成短音频/视频，或只调用 MediaCodec 创建/分配不播放声音），验证 `mediaserver` 不再 SIGABRT、软件编解码可用，同时回归 64 位 SurfaceFlinger/allocator/相机/录屏路径。
4. 回归当前证据到 #43/#04：本次现场未改动设备；无线 ADB 仍可用，切勿把重启/刷机当作本报告的修复动作。

## 6. 结论

- 根因定位：**32 位 mediaserver（AOSP prefer32 + 产品未启用动态 64/32 mediaserver）与只提供 64 位 `mapper.minigbm` 的 vendor 配置不一致**；32 位进程在 sphal 命名空间查不到 `/vendor/lib/hw/mapper.minigbm.so`，`GraphicBufferMapper` 抛 `gralloc-mapper is missing` 导致 SIGABRT。合法 32 位消费者确为系统 `mediaserver`。
- 当前未擅自改 source/vendor/system，未刷写、未禁用任何服务；待专项选择 A（system 配置）或 B（vendor 32 位 minigbm）并回归验证。
