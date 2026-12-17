# #38/#42/#44/#45/#46 发布与长稳目标 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号）
- 类型：纯离线记录/配置核对；未操作设备、未构建/刷写、未改 SELinux/槽位/OTA/源码。
- 证据：V3.8 发布目标与 M5/M6 条目；`MEDIA32/postflash-verify.md`；`Night-1216-0237/Recheck/{OVERNIGHT-ADDENDUM-20261216.md,Runtime/runtime-scan-01.txt}`；`Align01/`、`WiFi-Recovery01/`、`Prime01/`、`SD02/`、`Face01/` 等已有记录；产品树 3 个未提交文件。

## #38 同源全量构建

- 已有：SS03 增量复刻 `2d705f926` 两次独立重放 `boot.img` 相同（`8bcb0377989e`），与实机载荷比对 Image.gz、DTB、加载顺序、115/119 模块逐字节一致，剩余实质差异 TCPM/Goodix/HI1339/CCI 及 CPIO inode 差异；M6 `66de0f244`/`25fe0c024` 两次不同深度的干净内核构建输出相同 Image/Image.gz/导出表/16 模块/`boot.img` `be6f50d892a50d084a5d5c54c8d65dbfbd895d46f0fb65c780d92bfb42ec27bf`；1710 项导入零冲突、90 项配置 47 项待审；SD02 设备清单亦有 6710 导入无冲突记录。
- 缺口：尚未从干净源码树完成 **kernel + device_lenovo_tb371fc + proprietary_vendor_lenovo_tb371fc → boot/vendor/systemimage** 的完整统一构建与逐字节比较；旧 raw 提取/重打包流程仍存；闭源来源、公开原厂版本、提取脚本、工具链和全量 SHA-256 未全部锁定；当前工作树仍有 3 个未提交设备/sepolicy 文件。`Align01/Review/` 为待审候选，禁止组合刷写。`be6f50...` 复现包只用于复现，禁止当实机回退包。
- 裁定：历史内核复现证据保留，但正式全量复现未闭环；需专项构建/评审环境与完整产物对照，不在无人值守下重刷。

## #42 SELinux 正式收口

- 事实：当前设备仍为 `androidboot.selinux=permissive`/`permissive=1`（MEDIA32 刷后记录及多条日志）；已有 permissive 期间 AVC 拒绝线索（如 InputReader 读 `pwrkey/wakeup0/event_count`、storaged 访问 mmcblk0/stat、NPDecoder tmpfs memfd 等，按各日志窗口分属不同问题）；产品树 `sepolicy/vendor/file_contexts`、`hal_tb371fc.te` 及 `device.mk` 仍有他人未提交修改，不能视为实装或直接合并。
- 缺口：M5 要求在机主允许正式 enforcing 阶段后，用**最新已验源**最小权限重建，审完整 AVC、checkpolicy/secilc/neverallow、正式冷启、槽成功位、VINTF/全部关键 HAL P0 回归；不能把 permissive 启动、live enforcing 或临时豁免当正式收口；不修改全局共享库、不放宽策略。
- 裁定：正式 enforcing 需要专项阶段/设备与审定策略；当前保持 permissive 基线不变，不自动切 enforcing、不修改未提交 sepolicy；标记 blocked。

## #44 长期稳定性与待机

- 已有：历史 M3/M4 设备体验（SDHCI/vold、58.2 GiB 卡公共卷、Touch02 休眠恢复等局部结果）；V3.8 要求回归 zRAM 自启/内存限额/MGLRU/UCLAMP/唤醒锁/Doze/s2idle，并完成 M5 的多轮睡醒、旋转、Wi-Fi 开关长稳矩阵，记录通过/中止次数、首个异常同机日志、crash/tombstone/温控/待机耗电。
- 缺口：本轮无连续完整长稳窗口证据；未做真实无人值守外的多轮睡醒/旋转/开关 Wi-Fi 压力，历史单次或短窗结果不能拼成 #44；自动触发睡眠/解锁/播放/发热在默认静默约束下禁止，带坞合盖禁测。
- 裁定：需安全现场/授权与长时窗口，先只读采集再按单变量推进；继续 blocked。

## #45 A/B 更新、成功标记与回滚

- 事实：既有 runtime-scan：`ro.virtual_ab.enabled` 等属性为空，`CONFIG_DM_SNAPSHOT`/`CONFIG_DM_VERITY_FEC` 未开（#39 同样核对），`/metadata/ota/state` 为 0 字节、`/metadata/ota/snapshots` 为空，`update_engine` 在跑，`apexd-snapshotde` stopped，`/system/bin/bootctl`、`update_engine_client` 存在；`CONFIG_DM_USER=y`/`update_engine` 运行不证明 Virtual A/B 或 OTA 回滚已实现。
- 缺口：无 B 槽/OTA 成功标记/回滚实测证据；B 槽/bootloader/GPT/除 A 槽外的写入属明确禁止或专项；不能自动切槽/OTA/回锁。
- 裁定：#45 未实施 Virtual A/B 或 OTA 回滚，需专题立项、B 槽/备用救援与专项授权；当前保持 A 槽、不动 B 槽/GPT/bootloader，标记 blocked。

## #46 跨开发者复刻

- 事实：已有同机内核 clean build 复现记录（Image/Image.gz/导出表/16 模块/boot.img `be6f50...`、1710 导入无冲突）、SS03 增量重放、SD02/WiFi-Recovery 等设备/模块门禁记录；工具链/配置仍有 47 项待审，当前工作树 3 个未提交文件，外部原始闭源来源与提取链条未全部锁死。
- 缺口：缺不同开发者/独立机器按同一锁定工具链、干净源码与闭源来源完成 boot/vendor/systemimage 的逐字节复现与差异清单；不能只按 SHA 清单替换预编译模块/只改 CRC 宣称同源；不能自动 push 或上传本地台账。
- 裁定：已有复现基础但未达到跨开发者发布级复刻；需独立环境/冻结输入与完整产物门禁，标记 blocked。

## 综合等待条件

- #38/#46：需完整洁净构建输入/工具链/闭源来源锁定和独立构建环境，不自动重刷或 push。
- #42：需专项 enforcing 阶段、最新源重建与设备冷启回归授权。
- #44：需安全现场与长时窗口，不在无人值守下自动睡眠/解锁/压力播放。
- #45：需 B 槽/OTA/回滚专项授权与备用救援，当前严禁动 B 槽/GPT/bootloader。
- 报告归档 `D:/capture/TB371FC-20261216-OpenCode/38-46-release/release-readiness-offline-audit.md`，已同步 hub；未改任何配置/源码/设备。
