# [[TB371FC-M6-REPORT]] 社区基座进度 · 2026-12-13

沿用 ../COMMUNITY-BASE-01.md 的 50 项口径，每过一个独立验收点记 2 分。不按编译步骤、代码行数或等待时间加分。架构里程碑和功能可用性分别计数。该数字不能用于推断剩余工期或发布安全性。

|方向|已验/总数|完成度|距离下一项还差什么|
|---|---:|---:|---|
|统一构建|7/10|70%|脱离历史输出与镜像，整套可刷包的干净重建与实机冷启|
|VINTF 收敛|4/10|40%|旧接口退役、真实实现迁移、完整 Vendor 与系统策略和接口匹配、实机 VTS|
|Vendor 原生化|5/10|50%|新产品 Wi-Fi 实机联网、图形与 memtrack、音频等链迁移、旧入口退役和整包|
|设备基本功能|7/10|70%|影像指纹、供电休眠、外设综合，144 Hz 设置与大音量失真另挂跟踪|
|稳定与安全|1/5|20%|清除重启、循环压力、低功耗热稳定性、enforcing 冷启|
|社区交付|1/5|20%|三仓依赖与授权、独立环境全冷编、安装升级回退|
|合计|25/50|50%|三项重点为 16/30，约 53%|

本轮新增两项为新产品主清单生成、旧兼容矩阵和策略注入退出产品定义。只记构建端。没有把子集 COMPATIBLE 记成整机 checkvintf，未把六个新服务的离线编译记成刷入回归。

## 物理基线

TB371FC-UNIT-A，A 槽，Venus01 + C208。boot 前 40935424 B 的 SHA-256 为 a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240，vendor 前 564076544 B 为 2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80。本轮只读，未改分区、未重启或改音量。boot_id e6685a1e-6bb1-4990-ba84-d12f71deb861，23844 s 采样 boot_completed=1，system_server 918，后续电量 59%，3932 mV。SELinux Permissive，vendor.camera-provider-2-4 仍 restarting。C208 仍是 FCM 5、设备策略 30.0，checkvintf 返回 65，48 个未覆盖实例。禁止覆写版本消错。

## 构建侧

- 基线 c258d1aa9，依赖声明 92f6aa82b，仅本地。板级构建输入与 Git 路径内容已比对。单独的 Linux out，不碰原有 AOSP out。见 inputs02.txt 和 aosp17/device/lenovo/tb371fc/vintf/NATIVE.md。
- 移除旧 5/6 矩阵、旧 30.0 映射注入项和 BUILD_BROKEN_VINTF_PRODUCT_COPY_FILES。保留实际使用中的 hwservicemanager。为 Lights、Power、USB、Thermal、Wi-Fi、Supplicant、Boot Control 提供模块自身片段。另有 USB 音频片段。新产品 FCM 202704 与生成的 Vendor 策略目标一致。C208 和新产品不能互换。
- graph01 与 graph02 各自完整通过生成规则。对比 vendor-plan01.txt → vendor-plan02.txt，93 → 110。新增 14 个 SELinux 文件、group、passwd 与设备矩阵。旧规则明明能单独生成矩阵，却未选择打包。新规则也仍缺完整硬件和固件输入。计划条数不代表功能覆盖。
- negatives03.txt 记录 2 次正例与 7 个负例。移除 Thermal 仍能通过通用 checkvintf，板级检查明确拒绝。兼容性预检保留实机 ro.product.first_api_level=33 和 ACK 6.18.65 的配置。新产品未指定首发 API 时默认为 10000，调整前要显式保留 16 KiB ELF 检查。
- 6,753/6,753 步结束，41/41 个目标复核 SHA-256 成功。7 种关键服务均有对应唯一 init 入口和 exec 标签规则，6 个服务已编出 AArch64 ELF，LOAD 最小对齐 16384。libwifi-hal.so 有 NetlinkMessage::sequence 和 init_wifi_vendor_hal_func_table 两个符号。未证明真机切换成功、标签实际部署或网络与音频回归。见 service-labels02.txt、hal-binaries.txt、verified02.sha256。
- 新构建的 checkvintf 与旧主机工具 SHA-256 相同，fabf9076e2df8c48a6c462a580e29215c7124d5656757becddcc85e10d0098f4。real03.log 为 COMPATIBLE，仅覆盖当前已产的 10 个 VINTF 文件与框架快照。installed03.log 正确拒绝缺 Boot Control 程序的目录。没有完整候选镜像、刷写或回读。禁止以该目录为完整镜像。完整原始构建日志在 WSL /var/tmp/tb371fc-power-1212a/unified-1213/board-1213/。本目录 REPORT-INPUTS.sha256 核对 20 个证据文件。
- 新的 GPU 样本见 gpu-sample.txt。进程 646 同时持有 4 个 DRM fd，3 个共享 client-id 3。AIDL 的图形内存需要剔除 CPU 与 GPU 跨映射重叠、按 PSS 计量。禁止将重复 fd 的 resident 相加，亦不能按 client 去重后直接当作 PSS。

## 阻塞与下一步

- 单目标 out/target/product/tb371fc/vendor/bin/hw/android.hardware.boot-service.tb371fc，见 NATIVE.md 与 boot01.log。librecovery_updater.so: error: Load segment has alignment 4096 but 16384 required. libboot_control_qti.so 实测同为 4096。两个声明与哈希保留，不改 ELF，不关门禁，不改为通用 misc。
- 先验证开源高通 GPT 实现与现有后端的槽位、成功标记、快照状态行为，核实初始化的副作用。参考 [LineageOS 846dfb0](https://github.com/LineageOS/android_hardware_qcom_bootctrl/blob/846dfb0652cc142e1783cbe085783527bbe4a190/1.1/libboot_control_qti/libboot_control_qti.cpp#L487-L494)，bootcontrol_init 返回 bool 且可能触发 misc 初始化。当前接口声明为 void。未经核对勿直接代入或在实机调用。另一可行输入是验证行为相同且满足 16 KiB 的原厂库。未获取之前保留现机已通过的 GPT 实现。
- 本地两次提交累计 11 个文件，+280/-26，git diff --check 通过，未 push。
本地提交 a5b880e168f0871de7acc1a15f450a3f1672f11c
