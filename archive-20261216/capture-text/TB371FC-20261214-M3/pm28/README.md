# M3 · 休眠回卷与 BPF · 2026-12-14

同机实测范围为 Boot20 + Vendor21，boot ID 57dfca7f-236c-40be-b12c-a6f62e87762f。夜间没有发起挂起、亮屏、放音或写分区。此次无新增实机通过项。

## 触控

[设备时序](pm-device.log) 显示面板关闭时触摸已休眠。1333.112 秒 DWC3 挂起返回 -16，1334.019 秒 spi14.0 在回卷时尝试恢复触控固件失败。1365 秒面板真正启用后固件加载成功。因此先让面板掌管固件加载，暂不主张触摸是挂起失败的原因。另有 qcom/tb371fc/venus.mdt 读取 -2，发生于固件缓存时，尚无证据证明它是本次挂起中止原因。DT 选用 qcom/tb371fc 路径，早期包中该路径与 qcom/sm8250 的 11 个同名文件哈希相同，Vendor21 缺少该路径。需合并 Venus 交付时清掉重复与生命周期断点。

- [板级补丁](touch-unified.patch) 从当前 M3 工作树的 aosp17/kernel/unified 起应用，内含[驱动改动](touch-pm-28.patch)以及源文件与交付模块哈希。两个文件不可同时叠加。只在隔离目录验证，不接入首次 M3 ABI 对照。
- 旧方案的 IRQ 线程持锁等待 completion，PM 回调与 DRM 回调都能恢复固件。本版移除等待，由系统 PM 同步排空线程并持有一层独立 IRQ 禁用计数，回卷时只释放本层，保留屏幕关闭时的禁用状态。面板已注册为 DRM follower 时，只由面板回调关闭与加载固件。非 follower 保留原有 PM 顺序。
- 只读审查 b3f6312ed3d0e136c546d89cca38a647 提醒 completion 发布时序和工作队列问题。实际面板工作排入 system_freezable_wq，ACK 在设备挂起前冻结该队列，所以没有在系统 PM 路径额外取消工作。设备双击唤醒标志初始化为关，未验证手势唤醒。
- 原始 56 份文件重放验证，控制组模块与原 M3 字节相同。两个不同路径以 -j12、-Werror 构建候选，SHA-256 均为 8048331705836b263e450f8c03bab39f879dd522a24a403ca7b9db5732a70df6。严格 checkpatch 为 0/0/0。[模块差异](delta.log) 只动 nt36523_ts.ko，导入 61→58，其他 113 件未变。[ABI 与规则](check.log) 和 [Vendor25 实物核对](vendor.log) 通过。未生成或刷入新的组合镜像。
- 上机必须分别验证有线挂起被拒时没有额外固件失败、拔线后真实 s2idle 成功计数增长、亮屏恢复时只有面板触发一次固件加载、触摸及手写笔事件正常。IRQ 深度和唤醒事件仍属实机判据。

## BPF

[原始失败清单](ufs-early-errors.log) 里 9 项报 No such process，另有 1 项 FUSE。首次 BTF 修复后还剩[两项](native122-errors.log)。[本次逐项核验](live28.log) 通过读取实际系统对象与锁定树的 SHA-256、核查 19 个程序或链接节点并检查当次加载日志，确认 10 件哈希全对、17 个节点存在，仍有 2 个对象失败。已有 map 不等于链接已建立。

[只读主机检查](check-bpf.py) 使用 Python 3，参数为 Windows adb.exe 绝对路径，依赖同目录 bpf.tsv 和 ufs-early-errors.log。现机以退出码 1 明确报告未通过。表中 pin 由 A17 ELF 的全局函数与平台 bpfloader.rs 的路径规则导出。节点存在不能替代 cpustatsd 八核数据持续增长测试。系统更新后须重新核对对象与路径。

新门禁在 --require-m3 时检查实际 vmlinux 和交付 fuse.ko 的 7 个必要符号。Vendor 检查拒绝错路径、把 fuse 挪到 on boot 或条件触发、以及漏载 PAS。[旧 ELF 反例](reject-elf.log) 与 [rc 反例](reject-rc.log) 均被拦截。两份 M3 构建都通过。只有真机 boot 后重新运行检查，才可记为修复。
