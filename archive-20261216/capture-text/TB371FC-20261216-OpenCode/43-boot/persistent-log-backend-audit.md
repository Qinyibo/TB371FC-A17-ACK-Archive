# #43 持久日志后端只读评估（pstore/ramoops 与替代方案）

- 时间：2026-12-16（OpenCode-1216-A，接班号 81）
- 类型：纯离线只读核对；未重启/未刷写/未写 DT/未改内核配置/未操作设备。
- 证据：`D:/capture/TB371FC-20261216-OpenCode/43-boot/cross-boot-evidence.md`、`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Ramoops/`（post-boot-01、after-controlled-reboot、after-rollback、dtb.diff、build.log）、`Recheck/Boot/reboot-0606*.txt`、`Recheck/Garble/baseline-after-reboot.txt`；当前 clean 内核配置 `out/.config`、`fs/pstore/{Kconfig,blk.c,ram_core.c,Makefile}`。

## 1. 当前内核/DT 事实

- `out/.config`：
  - `CONFIG_PSTORE=y`
  - `CONFIG_PSTORE_RAM=y`
  - `CONFIG_PSTORE_CONSOLE=y`
  - `CONFIG_PSTORE_COMPRESS=y`
  - `CONFIG_PSTORE_DEFAULT_KMSG_BYTES=10240`
  - `# CONFIG_PSTORE_PMSG is not set`
  - `# CONFIG_PSTORE_BLK is not set`
  - `CONFIG_PSTORE_FTRACE` 未启用（配置中无启用项），`CONFIG_PSTORE_PSTORE_BLK` 相关依赖未开
  - `CONFIG_KEXEC=y`、`CONFIG_PANIC_TIMEOUT=0`；`CONFIG_MAGIC_SYSRQ_DEFAULT_ENABLE` 仅常规位（非持久后端的替代品）
- 当前 DTB reserved-memory：`ramoops@9e400000`，`reg=<0x9e400000 0x100000>`（1 MiB），`console-size=<0x80000>`，`record-size=<0x10000>`，无 `pmsg-size`/`ftrace-size`；启动日志：
  - `OF: reserved mem: 0x000000009e400000..0x000000009e4fffff (1024 KiB) map non-reusable ramoops@9e400000`
  - `pstore: Using crash dump compression: deflate`
  - `printk: legacy console [ramoops-1] enabled`
  - `pstore: Registered ramoops as persistent store backend`
  - `ramoops: using 0x100000@0x9e400000, ecc: 0`
- RP01 历史试验（已在 repo 外/旧 boot 回退，不再重做）：仅在 DTB 加 `max-reason = <0x04>`，`dtb.diff` 唯一变更该行；首启确认 `max_reason=4`、DT `00 00 00 04`、pstore 注册无报错；受控 `adb reboot` 后 `/sys/fs/pstore` 已挂载但 `dmesg-ramoops-0`/`console-ramoops` 均空。回退镜像 `ab22a4b2...` 恢复 `max_reason=2` 且不再有 `max-reason` 属性，pstore 仍空。
- 结论边界：当前 `ramoops` 路径下，即使 `CONFIG_PSTORE_CONSOLE=y` 且 `legacy console [ramoops-1] enabled` 在正常启动时已注册，受控重启后仍没有 `console-ramoops` 文件；因此不能把问题仅归因于 `max_reason` 过滤。**更早环节（DDR/保留内存跨重启是否保值、是否被 bootloader/固件清理或重写、ramoops 头部校验/写入失败）没有被证明**。在 `cross-boot-evidence.md` 中已明确不能把空目录唯一归因于 bootloader 清零。

## 2. 持久日志方案 read-only 对照

| 方案/入口 | 当前事实 | 可行性与约束 |
|---|---|---|
| 继续调 `ramoops` max_reason / console-size | RP01 已验证 max_reason=4 无收益，已回退；DT 与启动日志/受控重启记录齐全 | **禁止重复 RP01 或继续叠 DT 参数**；不能解决“重启后区域本身为空”的问题 |
| `pstore/blk` | 源码 `fs/pstore/blk.c` 存在，Kconfig 中 `CONFIG_PSTORE_BLK` 可配置，但当前配置未启用；需要 `CONFIG_PSTORE_BLK_BLKDEV`/模块参数指定**专用、未挂载**块设备与分区大小 | 需要专用分区/块设备与内核配置/打包变更，属于专项持久存储改动；当前没有已批准空闲分区，不得借用未知分区、动态分区剩余空间或写任意物理地址。只能在专项授权、明确设备与回滚后离线评估 |
| `pstore/pmsg` 或 ramoops `pmsg-size` | `CONFIG_PSTORE_PMSG` 未开，DT 无 `pmsg-size` | 仅记录用户态 pmsg，不能替代 console/kmsg；且同样依赖保留内存可用；需配置+DT/镜像改动，当前不作为主方案 |
| `pstore/ftrace` | 未启用、DT 无 `ftrace-size` | 只适合追踪缓冲，非异常重启首错日志主方案；同样需要内存持久化 |
| `logstore`/`/proc/last_kmsg` | 当前 kernel/产品无可用跨重启块设备后端；只有 charger 模式声明的 console/ramoops 访问权限；`/sys/fs/pstore` 空 | 无现成免改后端；不以修改 `/proc` 或添加用户态守护替代 |
| 主机侧实时转发 | 已配对无线 + 有线 ADB 可实时抓 logcat/kmsg；`D-Power-PMIC` 有任选主机端采集脚本先例 | **当前最安全、最可执行的补充**：可覆盖下次异常重启前到链路丢失前的日志；不能覆盖 bootloader/最早启动阶段，且无线会受 s2idle 影响；需现场/授权运行，不需要改设备持久后端 |
| 复用已有用户数据/分区写标记 | 不可行/越界 | 禁写 `/data`、`/metadata`、misc、GPT、未知保留区；不得用未授权物理地址或偷用分区 |

## 3. 只读裁定

- #43 当前可核实结论：`pstore/ram` 后端已注册但跨重启文件为空，RP01 已排除“`max_reason` 是唯一原因”；当前配置不支持 `pstore/blk`，无批准的专用持久块设备；不存在无需改配置/分区的现成合法持久日志后端。
- 不实施任何新的持久后端/DT/分区改动。下一次异常窗口只建议在用户安全条件与专项授权下做主机侧持续实时转发（保留设备侧同刻 uptime/bootreason/pstore 检查），并严格不写设备持久存储；不再重复 `max-reason` 试验，不用空 pstore 推断 panic/硬件复位。
- 若未来要引入 `pstore/blk`，需先有专用块设备/分区依据、容量/磨损/安全边界、内核配置与构建/刷入门禁、回退方案和专项授权，单独评审。
