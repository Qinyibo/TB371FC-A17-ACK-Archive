# SELinux 严格编译：258 策略输入最小对照
用于 281 后续 enforcing 离线排查，不等价于采集了 281 的完整策略。试验仅在 Ubuntu 私有工作目录，不写平板，不装载策略，不使用禁用 neverallow 的开关。

- 对 test-258 保存的十个原始 CIL 文件进行严格重编：退出 255，1617 个 neverallow 和 24 个 neverallowx 失败块。
- 仅从 system_ext_sepolicy.cil 的内存/临时副本移除以 phhsu_daemon 为主体的 146 条直接 allow/allowx，其余九个输入、secilc 工具和参数不变。严格重编仍退出 255，但剩 377 个 neverallow、0 个 neverallowx。该对照不是待刷策略。
- 剩余冲突至少涉及 vendor/plat_pub_versioned.cil 的 app_data_file/zoneinfo_data_file 允许项及 system_ext 的 lmkd sys_ptrace；不能把 377 个块一概归因于某个分区或 HAL。AIDL KeyMint 类型角色差异需单独处理。
- 原始编译日志、逐输入 SHA-256、移除行及可重放脚本都在本目录。下一步应准备与当前 Android 产品匹配的干净 system_ext / vendor 映射，再对 AIDL KeyMint、Gatekeeper 逐项加最小权限。取得严格编译通过的策略前，不上机强切 enforcing。
