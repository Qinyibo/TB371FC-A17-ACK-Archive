# TB371FC 统一镜像重建交接｜2026-12-06

## 目标与当前状态
TB371FC / SM8250，Android 16 / Linux 6.18.65。用可追溯源码独立重建同一套镜像：跟进协作者的 UFS、外设、Venus 和 USB 修复，保留本方四扬、前后摄校色、充电上报与已知可回退基线。**没有生成可刷的统一镜像；没有改写平板。** 各分支的实测不能算作同包通过。

| 环节 | 本轮临时状态 |
| --- | --- |
| Git | [私有整合分支](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/collab/tb371fc-sync-20261206) 远端 8cd66fc；本地 98a16a1 另含生物识别预检。协作者固定 51f2acd；本方四扬 a470c4e、前摄 43a1a2b、后摄 d235ee6、充电 7061bc2 均在祖先链。 |
| 内核 | 0012 Venus + 0013 DWC3 已完成一次编译；Image.gz、Module.symvers、venus-dec.ko 校验通过。与本方旧树共同导出的 21,640 个符号 CRC 无变化；V10 侧 42 个模块条目、3,114 项导入 CRC 校验通过。这些是 ABI 证据，不代替设备运行。|
| 显示 144Hz | 0010/0011 在上述源码上通过严格应用检查，另开隔离构建；前一个可用构建没有这两片，不要把它标为 144 Hz。最终仍要实测 60↔120↔144。|
| 板级 DTB / DTBO | 从已知 TB371FC 底树独立重建，普通启动 overlay 离线合并通过。已核 UFS、ADSP/SLPI、Venus、Pogo 节点及原有 QS pinmux。新底树哈希 d99574d4c6901860ba16c63798bd3d218dc59685b9807434761dd937517f07ae。仅有静态检查。|
| vendor | 已确认 09:43 本方 UFS EROFS 基线；SHA b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016，已独立生成保留 SELinux 标签的 stage0 镜像，离线回读提取通过，SHA 47aab2ae4d6d0e80fbf13846b81e1c8fd12fbff5bbd3dbf024db1bda1f462983；未包含修订 Codec2，也不等于最终四扬路由。保留原 FBE fstab，不照搬带 formattable 的版本。核对实际使用的 V10 四扬 HAL、相机覆盖和充电模块；旧 vendor 中存在不同哈希，不能假设它已有最终路由。|
| Codec2 | 已取得 raspberry-vanilla 固定源码 eb594b7f46997c7d5f3fe8bf36011b507b0746dc，归档 SHA 5868ee4026737b77cfc14845881a85bc57804b68820d2868c49680c30ca880c2，与协作者记录一致。其 no-show 补丁一段无法直接套用，因为固定源码已经只在 VP8/VP9 调用；保留原逻辑。已移植未知输入尺寸和仅非加密 GRALLOC ByteBuffer 的 CAPTURE 复用，干净源码 git apply --check 通过。**还未通过 Android Soong 编译，也没验证 APK 硬解。** |
| 生物识别 | 为并行任务，不阻塞合包；不要提前打开功能声明。指纹 GPIO23/85 与原厂 PM8150A L11 引用已核，6.18 连线诊断模块编译通过（只有硬件检查，不接认证）；目标 DTB 仍缺与原厂对应的供电节点，可信认证链未联通。已找到标称完整的 ZUI 16.0.474 归档，尚未核验签名或定位实际人脸实现。|

## 可拿来继续的文件
- Windows 工作树：D:\TB371FC-sync-20261206。入口 scripts/los23/native/pack-ack618-ufs-cloud.sh；先用 PREFLIGHT_ONLY=1 REQUIRE_VERIFIED_C2=1。配套说明在 docs/PORTING/TB371FC-SYNC-2026-12-06.md。
- D:\capture\TB371FC-20261206-UFS-BOARD-OFFLINE：工作产物、可复跑 stage-board-only.sh、排序后的 DTS、SHA256SUMS。用已验证原底树重跑打包阶段，或直接用归档最终板树；不要把属性排序不同汇报成内容差异。
- D:\capture\TB371FC-20261206-V10-KERNEL-ONLY-OFFLINE：V10 单变量内核诊断镜像 SHA d9d811bc7ec3970188bd258e98c3bea0542c15303a3f7c7c28c99e61a6e5a581，原 ramdisk、DTB 字节未改；另附 9 个 Venus 模块、11 个固件文件、SHA256SUMS。它不是统一包。
- 本地构建和源码在 WSL Ubuntu-24.04。内核输出 /var/tmp/tb371fc-sync-build.VZASUN/out，新增 144 Hz 构建 /var/tmp/tb371fc-sync-144-build.RAvEDW（看 build.log、build.exit 和 KERNEL-SHA256SUMS）。vendor stage0 与工作树在 /var/tmp/tb371fc-self-vendor.e1kROq；候选文件 vendor-self-rebuilt-stage0-NOT-VALIDATED.raw。Codec2 已打补丁源码 /var/tmp/tb371fc-codec2-patched.KVygVX；一并交付从上游干净归档可应用的重建补丁。新来源一律先校验 SHA。

## 交给下一位执行
1. 核验 144 Hz 新内核编译和模块 CRC。按同一内核的 Module.symvers 检查全部打包模块，而不只查文件名。若 144 Hz 新构建不通过，候选必须注明没有该功能，不混装旧显示模块。
2. vendor 用上述已知基线＋明确可追溯变更重建，保留 EROFS 的 UID/GID、SELinux 标签和 capability；比对 QS 固件、Android 音频 HAL 的真实挂载来源、四扬路由、前后摄组件/校色及充电上报的持久化，不只从文件名判断。
3. 在与目标 Android 16/Lineage 基线匹配的完整 Soong 树用固定 Codec2 源码和附件补丁构建 com.android.hardware.media.c2.v4l2；核对 libv4l2_codec2_common、libv4l2_codec2_components、AIDL 服务、VINTF、seccomp 和媒体列表。在没编出并核对接口前，不拿普通 Raspberry Pi 库冒充已经修订的库，也不把 Android 15 NDK 当作 Android 平台构建环境。正式打包保持 REQUIRE_VERIFIED_C2=1；若临时下掉硬解做过渡测试，另起明确标注“不含 Codec2”的诊断包。
4. 生成同轮 Image.gz、板级 DTB、模块、Module.symvers、boot_a.img、dtbo_a.img、vendor-ufs.raw、输入/输出 SHA256SUMS，必要时独立产出 super 并先做尺寸和分区映射检查。出包记录原始输入 SHA、commit、编译器、配置和全部变更；不把不同轮次的分区直接拼装。
5. 接机先读板型、槽位、回退基线、启动状态。验收顺序：重复冷启动与首次触控 → 四扬逐颗和 Android 正常播放 → 前后摄预览、拍照、录像及第三方 → 墙充净电流/温度 → 实际休眠与 USB/Wi-Fi 唤醒 → Venus AVC/HEVC（Surface/ByteBuffer、60/60+EOS，再做 1080p/长播）→ 刷新率及其它外设。USB 连数据时屏蔽深睡的补丁，只能证明息屏不掉线，和睡醒重连分别验收。
6. 未有针对候选的授权与回退确认，不刷写或重启。不触碰 xbl/abl/tz/hyp/aop、persist、userdata，保留原有回退方案。这份交接不是刷机命令。

