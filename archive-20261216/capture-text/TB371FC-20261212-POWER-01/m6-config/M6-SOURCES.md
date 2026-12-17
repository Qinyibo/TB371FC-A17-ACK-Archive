# [[TB371FC-M6-REPORT]] C208 源码重建检查

2026-12-13。沿用 Venus01 和 C208，镜像与回退见同目录 C208-HANDOFF.md，策略与实机验收见 M5-C208.md。本节离线，未替换任何分区。没有做完整 ROM 冷编或启用 enforcing。

## 输入

e5f5db0654226363a7221c2d5d15d3a3adbb6ea1 将实际启动镜像中的 97 个固件文件逐一锁定 SHA-256。旧 vendor 清单 167 项中，125 项在只读挂载的实体 C208 EROFS 内，40 项只在 ramdisk，2 项属于已退役相机叠挂，保留于迁移记录。最初的 sha256sum 与 sha1sum 命令对两次 Venus01 的独立解包都通过。见 inputs-c208.log、input-locations.log、rd-inputs.sha256。未提交固件。

4efdae82e 补 tools/extract-inputs.py。Python 3.12，默认只读。真实只读 ramdisk 与 EROFS 在内存临时目录提取并复验 222 项，73,719,052 字节。缺失、两类哈希损坏、符号链接、已有目标、输入子目录、重复路径与目录越界均拒绝，失败后没有成品或临时目录。测试后自动清理，未复制到硬盘。见 test-extract.log。只读评审 4a8ff193e5dbc7d89dd00eeb080232ac 仅提供验收建议。此子集不覆盖全部专有依赖，不能据此发布厂商二进制。

## 隔离构建

- 真实 A17 QPR2 tb371fc trunk_staging userdebug 图，WSL /var/tmp/tb371fc-power-1212a/m6-config/relative。只在私有挂载命名空间映射成相对 out。上游 hardware/interfaces ad6c3f901a7d9bcd7129c59c6b2bd59348c8e356 有旧 audio 与 light/aidl/default 本机修改。板级 Rust ILights 使用独立入口，未把改过的 AOSP example 收进源码。图使用预存 A17 产品树，和 Git 的最终 device.mk 有差异，不能宣称三仓干净构建。
- hardware/google/camera dee6c6743d086aa9b660b053b4f19dd6e45e083c。libgooglecamerahalservice 2863/2863，AIDL Provider/Device V4，导出 CameraServiceMain，PT_LOAD 0x4000。SHA-256 f7996ba7b58d44ec2c7bdf0a054da37a67b2836bfeb16a9b215fd9f376ca8074。见 a17-camera-framework.log，camera-lib.log。需要真实 CAMSS HWL 实现 EntryPoints.create_camera_provider。不能用模拟设备或空 provider 宣告通过。
- device/generic/goldfish 6d6774dfaa9afa24226c088e2a454e864b253c28、frameworks/opt/net/wifi d2c206d1d0861305ab584b4a5e9e4ecccc0d2a0d、external/wpa_supplicant_8 8b896aedfa40e5edda73cf2c2a070c93191fbb58。4356/4356。Lights V3、Wi-Fi V4、Supplicant V6 各自仅一份 rc 和 VINTF。三份可执行与两份 Wi-Fi 库 PT_LOAD 均 0x4000，完整 SHA-256 见 board-native-check.log，构建日志 board-native.log。

- f106d644b1ee49ce8d604197b63f73d7269a2989 补 AndroidProducts.mk、真实 Rust 背光和原生 Wi-Fi 产品入口。去掉旧板级手动链接脚本、两个 rc、重复 supplicant 补丁及冗余动态模块和 XML。A17 BOARD_WLAN_DEVICE=emulator 让 libwifi-hal.so 直接链接同一份开源 Goldfish nl80211 代码。Ninja 只展开 Lights、Wi-Fi 与 Supplicant 三个目标的 5575 条命令，命中 libwifi-hal-emu.a、三份 VINTF、Rust main.rs 和上游启动入口，未依赖已删路径、动态插件、fallback.a 或 libcld80211.so。见 board-closure.log、wifi-source-link.log。C208 旧库返回 -3，实际同时映射私有库与插件，不可单删。新 HAL 未上机。
## 未过的发布门槛

当前内核页大小 4096，产品 DeviceMaxPageSizeSupported=16384 且 DeviceCheckPrebuiltMaxPageSize=true。A17 check_elf_file.py 验 Boot Control AIDL 可执行通过，libboot_control_qti.so 和 librecovery_updater.so 的段对齐仅 4096，且图里没有这两个提取模块。C208 只读扫描 1251 个 ARM64 ELF，919 个未达到 16 KiB 对齐；对 13 个进程抽取的 98 个不同 vendor 可执行映射中有 31 个不满足。见 boot-abi.log、elf-pages.tsv、abi-live.log。此为源码重建风险，不能归因为当前运行崩溃。保留 GPT 后端，优先找等价源码或同机兼容产物。禁止关闭检查、用通用 BCB 替换或改写现有 ELF。

优先项为真实后摄 HWL 与旧入口成对替换，或独立恢复 QTI GPT 组件可编译性。仅在对应能力实测后再切换。已停止同一故障的刷写试错。实机旧相机进程仍在重试，不能计入稳定通过。策略仍有 83 种旧类型涉及 110 项。重新生成板级图并做全包比对之前，不用此输出制作可刷镜像。
## 设备与下一步

c208-latest.log 4113.13 秒同一次启动，system_server 918、Power 594、Widevine 584、cpustatsd 715 未换 PID，熄屏、42%、Charging、-352000 µA，A 槽。唯一 restarting 为 vendor.camera-provider-2-4，crash 缓冲区累计 820 条缺库。原始关键行与复现见 M5-C208.md。修改差异用 git diff e794f8d41..4efdae82e -- aosp17/device/lenovo/tb371fc，18 个文件 +337 -160。没有推送。下轮先核对独立 HWL 输入条件与帧处理能力，再决定真机切换。不要用旧相机兼容库或空服务把崩溃数字做低。

本地提交 4efdae82e4a60448077d0ee1ed50146a3fab0fbd
