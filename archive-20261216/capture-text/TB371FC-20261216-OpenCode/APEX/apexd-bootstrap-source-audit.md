# #APEX apexd-bootstrap 失败返回路径与只读诊断清单

- 时间：2026-12-16（OpenCode-1216-A，接班号 84）
- 类型：纯离线源码/配置核对；未操作设备、未重启、未改系统分区/APE​​X/init、未新增守护。
- 源码基准：`/mnt/aosp17/aosp17-qpr2-work/system/apex/apexd/apexd_main.cpp`、`apexd.cpp`、`apexd.rc`（AOSP17 工作树）；摘录归档 `APEX/apexd_main.cpp.txt`、`apexd_main_tail.txt`、`apexd_main_end.txt`、`apexd_bootstrap_start.txt`、`apexd_bootstrap.cpp.txt`、`apexd.rc.txt`。
- 已有证据：`D:/capture/TB371FC-20261216-OpenCode/APEX/apex-bootstrap-failure.md`、`43-boot/cross-boot-evidence.md`、`Recheck/Boot/reboot-0606*.txt`。

## 1. 源码调用链与失败返回点

1. init 服务定义 `system/apex/apexd/apexd.rc:13-21`：
   - `service apexd-bootstrap /system/bin/apexd --bootstrap`，`user root`、`group system`、`oneshot`、`disabled`、`capabilities SYS_ADMIN MKNOD`；
   - `reboot_on_failure reboot,bootloader,bootstrap-apexd-failed`。因此任何使该 oneshot 服务以失败/非零退出结束的路径都会触发重启，并被 bootloader/init 记录为 `bootloader,bootstrap-apexd-failed`。
2. `apexd_main.cpp:40-44`：`--bootstrap` 设置日志 tag `apexd-bootstrap` 并返回 `android::apex::OnBootstrap()`；`main` 使用 `InitLogging(argv, &KernelLogger)`，因此日志走 kernel logger（tag `apexd-bootstrap`），不是持久文件。
3. `apexd_main.cpp:119-176`：`main` 在分发 subcommand 前执行日志/umask/SELinux 回调/SIGTERM 处理（SIGTERM 自定义 `_exit(0)` 避免 userspace reboot 误触发 `reboot_on_failure`）、读取 `apexd.config.use_fiemap`/`ro.init.mnt_ns.count`/`apexd.config.file_backed_mount`/`apexd.config.brand_new_apex`、创建 ImageManager/SessionManager；这些初始化若异常崩溃也可能使服务失败，但正常无 APEX 校验退出码。
4. `apexd.cpp:2544 int OnBootstrap()`：
   - 读取 `ro.debuggable`（debug 时加载 test hook props）；
   - `AddPreinstalledData(instance)` 失败 → `LOG(ERROR) << st.error(); return 1;`；
   - 若 `IsMountBeforeDataEnabled()`（由配置/fiemap/mount namespace 决定）：
     - `GetImageManager()->WaitForDataBlockDevice()` 失败 → `LOG(ERROR)` + `return 1;`；
     - `ProcessSessions(ctx)`、`ScanDataApexFiles(...)`、`instance.AddDataApexFiles(...)`、`SelectApexForActivation()`（含 staged session/revert 处理）；
     - 置 `revert_on_error=true`、`fallback_on_error=true`（注释：staged session 激活失败应标记失败并重启；revert 失败时回退预装 APEX 以尽量启动）；
   - 否则（非 mount-before-data）：遍历预装 APEX，`IsBootstrapApex` 收集 activation_list，`PrepareResources(loop_device_cnt, apex_names)`；
   - 统一执行 `ActivateApexPackages(ctx, activation_list, ActivationMode::kBootstrapMode, revert_on_error, fallback_on_error)`；
   - `!result.ok()` → `LOG(ERROR) << "Failed to activate apexes: " << result.error_message; return 1;`；
   - 成功则 `EmitApexInfoList(..., true)`、必要时 `SaveChangedActiveApexes`、日志 `OnBootstrap done, duration=...`、`return 0`。
5. 结论：`bootstrap-apexd-failed` **只表示 `apexd-bootstrap` 服务以失败结束**，对应 `OnBootstrap` 的至少三类非零返回（预装 APEX/keys/blocklist 数据加载失败、mount-before-data 等待块设备失败、bootstrap APEX 激活失败），还可能是启动早期初始化/异常信号导致服务失败；bootreason 字符串本身**不包含子原因或退出码**。现有记录缺失败那次启动的 `apexd-bootstrap` kernel log（`OnBootstrap` 每个返回点前的具体错误消息）、APEX 会话/挂载状态和退出码，无法定位到具体子路径。
6. 06:06 事件的 `ro.boot.bootreason=bootloader,bootstrap-apexd-failed` 只能证明“在到达当前系统前有一次启动在 apexd-bootstrap 失败并由 init 重启”；第一次复位源（可能是 #05 类掉电/复位）仍未证；历史 SS02 同字符串不能默认同因。

## 2. 现有可复核事实与缺口

- 当前成功启动：`sys.boot_completed=1`，`apexd-bootstrap` 正常扫描 `/odm/apex`（不存在）、`/vendor/apex`、`/product/apex`（不存在）、`/system_ext/apex`、`/system/apex` 后正常完成；没有当前 APEX 损坏/签名错误的证据，倾向性低但不能排除 transient 状态。
- 06:06 前 uptime≈5257.98 s，重连后 uptime 归零；`reboot-0606-pstore.txt` 当前 `/sys/fs/pstore` 空；无失败启动的 kmsg/console（#43 已核定 ramoops 跨重启路径本身无产出，RP01 已回退勿重复）。
- 现有 `cross-boot-evidence.md` 指出：当前主机侧没有在 06:06 前保持实时 kernel log 转发；因此失败启动的 `apexd-bootstrap` 日志已随重启丢失。本轮不通过写系统分区、放宽 apex 校验、删除会话/回滚数据或新增守护来绕过。

## 3. 下一次异常窗口的只读诊断清单（需要安全现场/专项授权，不主动制造）
1. 主机侧（已配对无线/有线 ADB）持续实时转存 logcat 全部缓冲区及 `dmesg -w`/kernel log，至少覆盖 `apexd`、`apexd-bootstrap`、`init`、`vold`、`apexd-lsof` 标签；无线若因 s2idle 断开，只保留断前尾部，不循环重连或强保活。
2. 异常重启重连后的**同一新 boot 第一现场**只读采集：
   - `getprop ro.boot.bootreason`、`getprop persist.sys.boot.reason.history`、`getprop sys.boot_completed`、`cat /proc/uptime`、`/proc/sys/kernel/random/boot_id`；
   - `ls -la /sys/fs/pstore` 及 `cat /sys/fs/pstore/*`（当前为空也原样记录）；
   - `dmesg`（当前启动）、`logcat -b all -d`（当前启动）；
   - `mount | grep -E 'apex|/data|/metadata'`、`ls -la /apex /data/apex /metadata/apex 2>&1`（仅目录列表，不读私人数据）、`dumpsys apex`、可用时 `apexd --dump` 只读子命令（仅用于核对已挂载/激活列表，不写状态）。
3. 主机侧同时保留断联前最后时间戳、窗口内 `uptime`、USB/无线双路与 PMIC/供电日志，用于把第一次复位与 bootstrap 失败分开（不要合并为同一原因）。
4. 若在失败启动早期还能拿到内核/init 日志，优先抓 `apexd-bootstrap` 的 `LOG(ERROR)` 原文（`AddPreinstalledData`、`WaitForDataBlockDevice`、`Failed to activate apexes: ...`、`OnBootstrap done`）和 init 的 `reboot_on_failure` 退出码；仅凭 bootreason 不再猜测具体子路径。

## 4. 结论与交付
- 已完成 #APEX 的 apexd-bootstrap 失败返回路径源码核对与只读诊断清单；未改 system/APEX/init/产品树，未刷写/未新增持久化或守护。
- 阻塞：缺失败启动原始日志与第一次复位源证据；等下次异常现场或专项授权的实时留证条件；不重复 RP01、不制造危险重启。
- 报告归档 `D:/capture/TB371FC-20261216-OpenCode/APEX/apexd-bootstrap-source-audit.md`，已同步 hub。
