# #39 高价值 Kconfig 符号离线核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 111）
- 类型：纯离线配置/Kconfig 核对；未改 `.config`、未编译、未上机。
- 证据：`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Kconfig/high-value-config.txt`（机内只读采样）；当前 clean `.config`；`kernel/module/Kconfig`、`net/bluetooth/Kconfig`、`drivers/block/zram/Kconfig`、`drivers/md/Kconfig`、`drivers/thermal/Kconfig`、`fs/pstore/Kconfig`；输出摘录 `kconfig-audit-fast.txt`。

## 1. 当前 clean 构建配置（与机内采样一致）

- 未启用：`# CONFIG_MODULE_SIG is not set`、`# CONFIG_BT_LE is not set`、`# CONFIG_ZRAM_WRITEBACK is not set`、`# CONFIG_ZRAM_MULTI_COMP is not set`、`# CONFIG_DM_SNAPSHOT is not set`、`# CONFIG_DM_VERITY_FEC is not set`、`# CONFIG_THERMAL_NETLINK is not set`、`# CONFIG_PSTORE_PMSG is not set`、`# CONFIG_PSTORE_BLK is not set`。
- 已启用：`CONFIG_BT=m`、`CONFIG_BT_BREDR=y`、`CONFIG_ZRAM=y`、`CONFIG_ZSMALLOC=y`、`CONFIG_DM_VERITY=y`、`CONFIG_DM_DEFAULT_KEY=y`、`CONFIG_DM_USER=y`、`CONFIG_PSTORE=y`、`CONFIG_PSTORE_RAM=y`、`CONFIG_CRYPTO_LZO=y`、`CONFIG_CRYPTO_ZSTD=m`、`CONFIG_LZ4_COMPRESS=y`、`CONFIG_EXFAT_FS=y`、`CONFIG_EXFAT_DEFAULT_IOCHARSET="utf8"`。

## 2. 各符号存在性、父项与边界

| 符号 | Kconfig 事实 | 当前状态与风险/前置条件 |
|---|---|---|
| `MODULE_SIG` | `kernel/module/Kconfig` bool，select `MODULE_SIG_FORMAT`，依赖 OpenSSL 工具/签名密钥 | 未开。开启会要求模块签名验证，当前系统包含 15 个板级 OOT 模块（含 `tb371fc_*`），无签名/密钥链方案前会破坏模块加载；不属无人可改项。 |
| `BT_LE` | `net/bluetooth/Kconfig` bool，depends on `BT`，default y | `CONFIG_BT=m` 时未开。涉及蓝牙 LE 协议栈能力扩展，需真实控制器/应用回归；不能只凭符号名判断 BLE 可用性，当前不改。 |
| `ZRAM_WRITEBACK` | `drivers/block/zram/Kconfig` bool，depends on `ZRAM`；用户态需配置 `/sys/block/zramX/backing_dev` 等 | 未开。会引入回写 backing device 的存储/寿命/数据路径，当前无 backing device 设计与回收/加密边界，不开。 |
| `ZRAM_MULTI_COMP` | `drivers/block/zram/Kconfig` bool，depends on `ZRAM`；IDLE recompression 需 `ZRAM_TRACK_ENTRY_ACTIME` | 未开。需压缩算法/性能/内存回收实测；不能无目标套用。 |
| `DM_SNAPSHOT` | `drivers/md/Kconfig` tristate，depends on `BLK_DEV_DM`，select `DM_BUFIO` | 未开。仅快照 target；不等于 A/B OTA 可用，`DM_USER=y` 也不能推出 OTA。涉及快照/回滚需专项与 B 槽/OTA 门禁。 |
| `DM_VERITY_FEC` | `drivers/md/Kconfig` bool，depends on `DM_VERITY` | 未开。只有生成/写入 FEC 数据并由 update_engine/dm-verity 真正使用时才有意义；当前 verity/hashtree 状态与 FEC 数据均未证，不启用。 |
| `THERMAL_NETLINK` | `drivers/thermal/Kconfig` bool，depends on `NET` | 未开。Thermal netlink 为管理/事件接口，AOSP 当前消费者与温控回归未证；不能当作修复温控。 |
| `PSTORE_PMSG` | `fs/pstore/Kconfig` bool，depends on `PSTORE`，select `RT_MUTEXES`；导出 `/dev/pmsg0` | 未开。需用户态写 pmsg 且 DT ramoops 含 pmsg-size；不能解决当前 pstore/ramoops 跨重启空目录问题，RP01 max_reason 已证无效并回退，不重复。 |
| `DM_USER` | `drivers/md/Kconfig` tristate，depends on `BLK_DEV_DM` | 已是 `y`；其存在不证明 user-space block daemon/OTA/快照可用，需要具体 daemon 与协议。 |

## 3. 裁定与下一步

- 8 个未开高价值符号均真实存在且父依赖满足/可满足，但没有一个具备当前可独立推进的原生修复目标与消费者验收证据；不因“符号存在”批量打开，也不做无目标 Kconfig 试验。
- 其中 `MODULE_SIG`、`ZRAM_WRITEBACK`、`ZRAM_MULTI_COMP`、`DM_SNAPSHOT`、`DM_VERITY_FEC`、`PSTORE_PMSG` 涉及签名链、存储写回、OTA/回滚、跨重启日志等专项边界；`BT_LE`、`THERMAL_NETLINK` 需设备/框架消费者与回归验证。保持当前配置不变，等待具体故障/消费者证据与专项授权。
- 若未来推进，按单变量：先列用户态消费者/真实文件/属性后只编译隔离候选并过完整门禁；不得一次套全套配置，也不得与 LPM/充电/PPS 候选混刷。
