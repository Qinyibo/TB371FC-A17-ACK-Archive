# [[TB371FC-M6-REPORT]] A17 原生 Vendor 的七个核心服务 · 2026-12-13

## 已验范围

本地源码提交 3c482745f 和 882378137。当前产品 tb371fc/trunk_staging/userdebug。在隔离输出目录用原生 Soong 和 Ninja 完成 42 个目标。包含 Boot Control、背光、电源、温控、USB、Wi-Fi 和 Supplicant。7 个 ARM64 服务各有唯一的 init 入口，所有 PT_LOAD 都至少对齐 16384。8 个片段、主清单和兼容矩阵与现有框架元数据交叉检查 COMPATIBLE。原始摘录及 42 件哈希见 result04/，该目录 SHA256SUMS 可核验 19 份记录。

Boot Control 可执行文件 136704 B，SHA-256 为 0434783c15c26ae41bf0e18be64bfbb71d4f7c316a025a2749cdbb59274fd688。两份旧 4 KiB 库已退出产品。完整减项见 removed.txt，计划从 110 项到 104 项。移除 board 旧手工链接和重打包脚本及重复 file_contexts。仅保留 sepolicy/vendor 里的正式标签。

上游 LineageOS/android_hardware_qcom_bootctrl 固定 846dfb0652cc142e1783cbe085783527bbe4a190。新目录二次导入源码和 NOTICE 的 7 个哈希全部一致。上游默认表会额外命中本机 featenabler、recovery、uefisecapp 和 vbmeta_system。适配后主机编译的两张表和原库引用的 39 与 33 项数据逐字节相同。最终可执行文件检查到 39 项，恢复专用函数 prepare_boot_update 位于链接前的 gpt-utils.o，未在链接后的未剥离 ELF 发现该符号。未测试 GPT 写入、冷启动、快照或 OTA。未获准使用新服务改槽或初始化 misc。

## 速度与限制

- 这次改了 Android.bp，m nothing 的构建图生成耗时 14 分 11 秒。编译中断在 5956/6816，重启后 Ninja 补跑 874 步，终态 874/874，退出 0。
- 旧命令无变化也重跑 19 步。Ninja -d explain 显示 HIDL 的 IBootControl.h.d 缺失，保留 depfile 和 rsp 后，无改动 7.073 秒、0 步。只触碰隔离副本 service.cpp 的时间戳触发编译、链接、strip 和安装，8.640 秒、4 步。没有改源码语义，哈希一致。以上是热构建单服务耗时，不含生成图、镜像、刷机、开机。
- 104 个规划文件实存 75，29 个缺项见 missing04.txt。全计划 dry-run 还有 14822 步。统一构建 113 个模块里有 12 个 Vendor 模块不在这版计划，音频 rc 引用其中两个。图形、完整音频 APEX、固件及权限、其余 HAL、完整镜像 VINTF、SELinux enforcing 与实机回归均需另验。本轮未生成原生 Vendor 镜像。
- 实机只读，Venus01 + C208，boot_completed=1，boot_id e6685a1e-6bb1-4990-ba84-d12f71deb861，uptime 28086 s，system_server 918，电量 59%，3932 mV。相机仍 restarting，SELinux Permissive。未刷写、未重启、未改音量、未 push。沿用上轮 25/50 的独立验收口径。