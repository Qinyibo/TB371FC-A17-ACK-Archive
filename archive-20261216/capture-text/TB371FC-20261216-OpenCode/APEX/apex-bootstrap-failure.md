# #APEX · bootstrap-apexd-failed 与启动前复位分开核对

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 14）
- 类型：**仅离线只读核对**；未重启、未刷写、未操作设备
- 证据：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Boot/reboot-0606.txt`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Boot/reboot-0606-pstore.txt`
  - `D:/capture/TB371FC-20261216-OpenCode/43-boot/cross-boot-evidence.md`
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 第 3 节

## 1. 可证实的事实

| 事实 | 证据 | 边界 |
|---|---|---|
| 约 06:05 前 uptime ≈ 5257.98 s，06:06 ADB 断连重连后 uptime 归零 | `reboot-0606.txt`、交接记录 | 只知断连前后 uptime 变化，不知第一次复位前一刻内核/用户态状态 |
| 新启动的 `ro.boot.bootreason = bootloader,bootstrap-apexd-failed` | `reboot-0606.txt`、`reboot-0606-pstore.txt` | 这是 bootloader 回报的启动原因；不是第一次复位的直接原因 |
| 历史前项 `bootloader,bootstrap-apexd-failed,3929282`，再前是 `reboot,shell,3923721`、`reboot,shell,3923473` | `reboot-0606.txt` | 时间/计数 token 不可直接当 uptime 秒用；只能说明某次启动在该阶段失败 |
| `apexd.rc` 中 `apexd-bootstrap` 配置 `reboot_on_failure reboot,bootloader,bootstrap-apexd-failed`（另有 `apexd` 配置 `reboot_on_failure reboot,apexd-failed`） | `reboot-0606-pstore.txt` | 字符串与该配置一致，外部可解释为 bootstrap 阶段非零退出触发重启 |
| 当前成功启动的 dmesg 中 `apexd-bootstrap` 扫描 `/odm/apex`(不存在)、`/vendor/apex`、`/product/apex`(不存在)、`/system_ext/apex`、`/system/apex` 后日志在抓取处截断 | `reboot-0606.txt` 的 `==DMESG_APEX_REBOOT==` 段 | 这是**成功启动**的日志，不能证明失败那次发生了什么；dmesg 不保存上一次启动 |
| 当前 `/sys/fs/pstore` 为空 | `reboot-0606.txt`、`reboot-0606-pstore.txt` | 无失败启动的 dmesg/console 可倒查（见 #43） |

## 2. 分清三件事

1. **第一次复位（启动前）**：06:06 前系统失联，原因未知。`reboot`、`bootloader` 或硬件掉电都有可能；可能与 #05（拔坞/插电脑附近异常重启）现象相近，但本次没有 bootreason 指向 #05，**不并入 #05**。
2. **bootstrap 失败**：新启动在 `apexd-bootstrap` 阶段失败，init 按 `reboot_on_failure` 重启，bootloader 回报 `bootstrap-apexd-failed`。这只能由 `persist.sys.boot.reason.history` 加 `apexd.rc` 配置推断；缺失败启动的 init/apexd 原始日志。
3. **后续成功启动**：当前系统 `sys.boot_completed=1`，`apexd-bootstrap` 正常扫描预装 APEX。

## 3. 失败的候选原因（均未证实，不选边）

- 上次异常复位时 APEX 暂存区/挂载状态不干净（如 `/data/apex` 会话目录、rollback 残留），导致本次 bootstrap 失败；需失败启动的 apexd 日志才能确认。
- 存储 I/O 异常或 `/metadata`/`/data` 未就绪导致挂载失败。
- 预装 APEX 文件本身损坏或签名/版本校验失败。目前成功启动后扫描同一批预装 APEX 正常，倾向性较低但不能排除。
- 外部复位（例如掉电）丢失已写缓存，使这次启动看到不一致状态；与 1 相关。
- 旧 `SS02` 历史同样出现一次 `bootstrap-apexd-failed`，无失败栈；**不默认两次同源**。

## 4. 本轮结论与后续

- 已证：字符串由 `apexd-bootstrap` 的 `reboot_on_failure` 配置产生；某次启动确在该阶段失败并重启；当前启动正常；无 pstore/失败启动日志，无法再倒推第一次复位源。
- 未证：第一次复位源、bootstrap 失败的原始退出码/挂载错误、是否与 #05 同源、SS02 是否同因。
- 合法后续（不制造危险复位）：
  1. 不重复 RP01。按 #43 方向，优先主机侧实时转发日志（logcat 持续到主机）以覆盖下次异常；需授权/条件。
  2. 下一次若再出现异常重启窗口，立即保存 `persist.sys.boot.reason.history`、`logcat -b all`（当前启动的 apexd/init）、`dmesg`、`/apex` 与 `/data/apex` 挂载状态、`dumpsys apex`。
  3. 仅离线阅读 AOSP `system/apex/apexd` 的 bootstrap 失败返回点，准备只读诊断命令清单；不改系统分区、不新增守护。
