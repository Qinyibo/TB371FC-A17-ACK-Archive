# #41 4 KiB 在机与 16 KiB 兼容边界 · 离线核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 123）
- 类型：纯离线配置/证据核对；未改内核配置、未改对齐、未编译/刷机/操作设备。
- 证据：clean 内核 `out/.config`；产品 `BoardConfig.mk`；`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Runtime/runtime-scan-01.txt`；V3.8 #41 条目。

## 1. 当前事实

- 当前 clean 内核配置为 `CONFIG_ARM64_4K_PAGES=y`、`CONFIG_PAGE_SIZE_4KB=y`、`CONFIG_ARM64_PA_BITS_48=y`、`CONFIG_PAGE_SIZE_LESS_THAN_64KB=y`；`16K/64K` 页配置未启用。`BoardConfig.mk` 使用预打包统一内核输出（`BOARD_VENDOR_KERNEL_MODULES`），未在板级改写页大小。
- 当前设备/镜像运行基线为 4 KiB 页面（内核、vendor 模块、EROFS、dm 均基于此），已有验证仅覆盖 4 KiB；本轮没有 16 KiB 设备或 16 KiB 内核/系统镜像，不能据 V3.8 的“26 个例外”摘要声称通过或失败，相关原始例外清单/对齐表未在本次证据中重新核到，标缺证。
- 说明：`runtime-scan-01.txt` 仅包含运行态属性/服务/内核配置采样，不含所有 ELF 的 program header 对齐、OOT 模块 vermagic/size、EROFS 块布局或 16 KiB 装载反例。

## 2. 离线裁定与边界

- **保持 4 KiB**：不在无人值守下切换 16 KiB 页配置、修改 vendor ELF 对齐/链接选项、改 `BOARD_KERNEL_PAGESIZE`、重新打包 boot/vendor 或放宽全局对齐门禁。
- 16 KiB 兼容边界涉及：内核页大小与 boot/DTB、所有 vendor/apex ELF 的 `PT_LOAD` 2 MiB/16 KiB 对齐、OOT 模块 vermagic/布局、EROFS/分区与 dm-verity、HAL 闭源库（Goodix/QTI sensors/Venus 等）可重定位性；4 KiB 在机运行不能外推 16 KiB 可启动。
- 当前没有故障触发要求升级到 16 KiB，也没有可离线完成的“安全单变量”配置改动；保留 4 KiB 与现有全局对齐门禁，标注为专项/未来目标前只读审计项。

## 3. 若未来专项要求 16 KiB（先离线只读）

1. 固定当前 4 KiB 回退镜像与哈希；在隔离副本只读盘点所有 ELF（vendor、system、apex、OOT 模块）program header 对齐与最低页大小需求；
2. 核对统一内核是否支持对应 16 KiB 配置、boot 容器/压缩/DTB 与 EROFS 块大小/对齐、闭源库能否装载；
3. 用独立 16 KiB 构建做静态/模拟器门禁，完整保留 4 KiB 基线与回退；未通过前不触碰设备。
- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/41-pagesize/pagesize-audit.md`，已同步 hub。
