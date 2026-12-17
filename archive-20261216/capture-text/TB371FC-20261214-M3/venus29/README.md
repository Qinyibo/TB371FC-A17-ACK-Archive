# Venus29 · 固件与模块加载职责迁移

本轮是 M3 休眠故障的独立候选。实机仍为 Boot20 + Vendor21，未试刷。此补丁没有与 USB、触控、性能参数或新编码器混装。

## 现机证据

[同机只读采集](live.log) 中视频节点为 qcom-venus-decoder，设备树指定 qcom/tb371fc/venus.mdt，运行时固件目录为 /vendor/firmware。当前 /vendor/firmware/qcom 下仅有 sm8250。开机从 ramdisk 加载成功，切根后元数据路径缺失。在 1332.981533 秒出现 (NULL device *) Direct firmware load for qcom/tb371fc/venus.mdt failed with error -2。随后 a600000.usb 报 -16，内核明确将该次挂起中止归给 USB。

对应锁定的 ACK 6.18.65 源码中，drivers/base/firmware_loader/main.c 的 cache_firmware 用空 device 请求此前固件；__async_dev_cache_fw_image 失败后移除缓存记录。drivers/media/platform/qcom/venus/core.c 的 probe 和错误恢复均调用 venus_boot。drivers/soc/qcom/mdt_loader.c 使用 request_firmware_into_buf 加载分段，内核为此设置 FW_OPT_NOCACHE。仅补 mdt 不能保证后续重载。因此迁移驱动和被选中的所有段，保留原始哈希。固件缓存报错是否消失与是否完成 s2idle 分开验收。

## 改动与测试

- [候选源码差异](venus29.patch) 基于 79e6a3990 加当前 M3 工作树，git apply --check -p1 --directory=aosp17 已通过。隔离目录只有这一项职责迁移。正式产品和两个已验回滚点保持原状。
- [MDT 文件头分析](mdt.log) 与 [SHA-256 清单](required.txt) 显示只需 mdt、b02 至 b10、b19，共 937,888 字节。旧两套有 24 个普通文件共 1,883,996 字节。通用目录的 b00 和 b01 拼接后与 mdt 逐字节相同。未增加闭源依赖。
- 改为 Vendor 的原生 early-init 在 PAS 之后先装 venus-core.ko，再装 venus-dec.ko。[首阶段回读](final-payload.log) 移除 24 份固件、两个模块和一个空目录。其余只变更三个模块索引。内核、DTB 及 114 个模块逐个不变。Boot 从 31,592,448 减至 30,269,440 字节。
- [构建门禁](release.log) 与 [哈希](hashes.log) 已留存。ckati 从设备产品规则选出 [11 条目标路径](venus.files)。host_init_verifier、checkpolicy、checkfc、neverallow 及与 RC9 平台策略合并的 secilc 已通过。version_policy 对照组与 Vendor25 已有策略逐字节一致。
- [最小 EROFS 样本](negatives-final.log) 仅验证涉及的 44 个条目，0 unlabeled，98 个首阶段模块、16 个 Vendor 模块，后者含 14 个自动加载项和 2 个既有可选项。5 个错误样本均被拦截。样本不构成完整 Vendor，不可刷写。未重跑 Soong 全图，也没有以 Vendor25 已有 VINTF 结果充当本候选的全量验证。

## 后续准入

WSL 目录 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus29。仅 handoff/boot/boot.img 是最终离线 boot 对照，SHA-256 为 fc142f63027a06e7d0d8ad796505044e4f2fb8049bf76b54db4b4a16b9d637d6。它依赖迁移后的同批完整 Vendor，严禁单刷。先验 M3 ABI 组合，后续在单独的原生产品阶段合入此变更，编齐正式 Vendor、验证标签、模块、VINTF、依赖和回退对，再按配对流程上机。验证开机解码节点、真实解码、挂起前后缓存与唤醒后重复解码，不能以节点出现代替播放通过。
