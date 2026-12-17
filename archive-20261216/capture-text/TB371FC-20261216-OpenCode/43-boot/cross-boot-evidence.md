# #43 异常重启后没有上一次末期记录 · 跨启动留证链核对

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 5）
- 类型：**仅离线只读核对**；未重启/未刷写/未操作设备
- 证据：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Boot/reboot-0606.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Boot/reboot-0606-pstore.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Ramoops/`（build.log、after-controlled-reboot.txt、after-rollback.txt、post-boot-01.txt、boot-rp01.img）
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Garble/baseline-after-reboot.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 第 3、4、4e、4g、4h 节

## 1. 观测事实（按启动分开）

| 启动/事件 | 观测 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| 06:06 前正常启动 | 最后只读查询 uptime 约 5257.98 s，仅做只读 ADB 查询 | 该次启动至少存活约 88 分钟并曾正常响应 | 无法知道第一次复位前最后的内核/用户态状态 |
| 06:06 后重连的新启动（boot 0a0017e6…?） | uptime 归零；`ro.boot.bootreason=bootloader,bootstrap-apexd-failed`；`persist.sys.boot.reason.history` 首项 `bootloader,bootstrap-apexd-failed,3929282`，其后 `reboot,shell,3923721`、`reboot,shell,3923473`；`sys.boot_completed=1`；`/sys/fs/pstore` 空；`apexd.rc` 中 `service apexd-bootstrap ... reboot_on_failure reboot,bootloader,bootstrap-apexd-failed` | 说明在到达当前正常系统之前，**至少有一次启动在 apexd-bootstrap 阶段失败并触发重启**；bootloader 报告了对应 bootreason | 不能倒推第一次复位的原因（可能是 #05 类掉电/重启、也可能是其他）；不能把历史里 token 3929282 直接当 uptime 秒；没有 pstore 就没有失败启动的内核日志 |
| 手动重启（garble 后 72cc937b…） | `ro.boot.bootreason=reboot`；pstore 空；history 见 `reboot,3946947`、`bootloader,3932470`、`bootloader,3930808`、`reboot,shell,3930643` | 说明历史里确实出现过多次 bootloader 报告的启动/重启原因，但每次只能由 bootloader/init 记录；当前不能映射到具体事件 | 不能把 `bootloader,*` 各项合并成同一次故障 |
| RP01 试验（boot-rp01.img） | 只改 DTB `ramoops@9e400000` 的 `max-reason=<4>`；首启确认 `max_reason=4`、DT `00 00 00 04`、dmesg 中 `pstore` 注册无解析错误；受控 `adb reboot` 后 `/sys/fs/pstore` **已挂载**（`none /sys/fs/pstore pstore rw,...`）但 `dmesg-ramoops` 与 `console-ramoops` 均空；随后回退 boot-dp（`ab22a4b2…`），`max_reason=2`、DT 属性消失、boot_a 回读哈希一致 | **max_reason 过滤不是唯一原因**：即使允许 SHUTDOWN dump 且 pstore 挂载，仍无跨重启文件；内存保留/清零等更早环节也有问题 | 不能断言就是 bootloader 清零；无法区分 DDR 复位重训、firmware 清理、映射/写入问题、其他复位类型 |
| 后续重启（KB01/app 等） | 72cc937b、90e7532e 等多次启动 `/sys/fs/pstore` 仍为空 | 持续性缺失，非单次偶发 | 同上 |

## 2. #05 与 APEX 启动异常分开

- **#05（拔坞/接回电脑附近异常重启）**：仅复现一次，`bootreason=reboot`、pstore 空，当轮无法区分拔坞还是插电脑；与 06:06 的 `bootloader,bootstrap-apexd-failed` 字符串和触发场景不同。
- **#APEX（bootstrap-apexd-failed）**：由 `system/etc/init/apexd.rc` 的 `apexd-bootstrap` `reboot_on_failure` 配置产生；只说明某次启动失败发生在 apexd-bootstrap 阶段。06:06 会话在只读查询期间断联，可能是第一次复位后新启动在 bootstrap 失败再重启；也可能是单次失败启动；没有第一次复位的 bootreason 或 pstore，不能归并。
- 历史 SS02 同样出现过一次 `bootloader,bootstrap-apexd-failed`，无失败栈；两次不能默认同源。

## 3. 为什么没有上一轮末尾日志（当前证据边界）

1. `ramoops` 分区 `0x9e400000..0x9e4fffff`（1 MiB）在设备上存在且驱动注册（`console-size=0x80000`, `record-size=0x10000`, `pmsg-size=0`, `ftrace-size=0`）。但 `console-ramoops` 也从未在重启后出现；RP01 已排除“只因为 max_reason=2”。
2. 普通 Android 启动没有发现用户态服务在启动早期读取并删除 pstore 的证据（只有 `vendor.charger` 声明了 `pstore/console-ramoops`、`/proc/last_kmsg` 访问权限；正常启动未运行 charger 模式）。尚未证明是否存在其他消费或提前清理路径。
3. 上一次启动的 logcat 不可跨重启保存；`logcat -b crash` 只能看到**当前**启动的崩溃（如 15:56 的 mediaserver SIGABRT），不能补回上一 boot。
4. 因此：#05/#APEX/#15 等“异常重启后要定因”的问题目前被同一可观测性缺口阻断。

## 4. 结论与后续（不做危险复现）

- 现阶段能够确认的只有“某次启动在 apexd-bootstrap 阶段失败，init 按配置触发重启，bootloader 回报 `bootloader,bootstrap-apexd-failed`”；不能确认第一次复位的源，也不把 06:06 与 #05 合并。
- RP01 已试且无效并回退（不要重复 RP01）；不要在同一路径继续叠 `ramoops` DT 参数。
- 合法推进方向（需独立依据/专项授权，不能偷用空闲分区或任意物理地址）：
  1) 先从主机侧已配对无线/有线实时转发内核日志并在正常重启窗口留存（覆盖不到 bootloader/最早阶段的部分需注明）；
  2) 评估真正跨重启持久的 pstore/blk 等后端所依赖的专用存储与配置（属于专项变更，未授权不实施）；
  3) 仅做只读核对：apexd-bootstrap 失败条件、现有 bootstat/boot reason 历史和可公开日志路径；等有真实异常再抓，不主动制造危险复位。
- 真机门禁：不带坞合盖/息屏/强拔，无日志不盲重启。
