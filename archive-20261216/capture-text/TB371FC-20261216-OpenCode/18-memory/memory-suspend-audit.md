# #18 内存与休眠调度 · 离线配置与证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 132）
- 类型：纯离线配置/源码/既有证据核对；未操作设备、未改 `.config`/init/cgroup/内核、未做压力或休眠测试。
- 证据：产品 `aosp17/device/lenovo/tb371fc/memory/init.tb371fc.memory.rc`、`rootdir/fstab.tb371fc`、`rootdir/init.tb371fc.rc`；clean 内核 `out/.config`；`Night-1216-0237/Recheck/Runtime/runtime-scan-01.txt`；V3.8 #18、#39 条目与项目既有记录。

## 1. 当前配置事实

- 内核 `.config`：`CONFIG_CGROUPS=y`、`CONFIG_MEMCG=y`、`CONFIG_CGROUP_SCHED=y`、`CONFIG_CGROUP_FREEZER=y`、`CONFIG_CGROUP_BPF=y`、`CONFIG_PSI=y`、`CONFIG_UCLAMP_TASK=y`、`CONFIG_UCLAMP_BUCKETS_COUNT=20`、`CONFIG_UCLAMP_TASK_GROUP=y`、`CONFIG_SCHED_AUTOGROUP=y`、`CONFIG_LRU_GEN=y`、`CONFIG_LRU_GEN_ENABLED=y`、`CONFIG_LRU_GEN_WALKS_MMU=y`、`CONFIG_SWAP=y`、`CONFIG_ZSMALLOC=y`、`CONFIG_ZSMALLOC_CHAIN_SIZE=8`、`CONFIG_ZRAM=y`、`CONFIG_ZRAM_BACKEND_LZ4=y`、`CONFIG_ZRAM_BACKEND_LZO=y`、`CONFIG_ZRAM_BACKEND_ZSTD=y`、`CONFIG_ZRAM_DEF_COMP="lzo-rle"`、`CONFIG_CRYPTO_LZO=y`、`CONFIG_CRYPTO_ZSTD=m`、`CONFIG_LZ4_COMPRESS=y`；`CONFIG_ZRAM_WRITEBACK`/`CONFIG_ZRAM_MULTI_COMP` 未开（见 #39）。
- 休眠/调度：`CONFIG_SUSPEND=y`、`CONFIG_SUSPEND_FREEZER=y`、`CONFIG_PM_SLEEP=y`、`CONFIG_PM_SLEEP_SMP=y`、`CONFIG_PM_WAKELOCKS=y`、`CONFIG_CPU_IDLE=y`、`CONFIG_CPU_IDLE_GOV_MENU=y`、`CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y`、`CONFIG_CPU_FREQ_GOV_SCHEDUTIL=y`、`CONFIG_PM_DEVFREQ=y`、`CONFIG_PM_OPP=y`、`CONFIG_LOCKUP_DETECTOR=y`；但 `CONFIG_PM_WAKELOCKS=y` 只表示接口存在，不代表实际 s2idle 进出功耗/延迟验收。
- 板级 init `memory/init.tb371fc.memory.rc`（`on init`）：
  - `/sys/fs/cgroup/apps/memory.high=5905580032`（5.5 GiB）、`memory.swap.high=3221225472`（3 GiB）；
  - `/sys/kernel/mm/transparent_hugepage/hugepages-64kB/enabled=always`；
  - `/sys/kernel/mm/transparent_hugepage/shmem_enabled=within_size`；
  - `/proc/sys/vm/page-cluster=0`；
  - `/sys/block/zram0/comp_algorithm=lz4`。
- `fstab.tb371fc`：`/data` 为 f2fs `noatime,nosuid,nodev,discard`，FBE metadata encryption、v2；无 swap 分区项；zram 由内核/Android 用户态配置，不靠 fstab swap。
- `rootdir/init.tb371fc.rc`：早期 `mkdir /dev/cpuset/display`、绑定 `cpus 4-7`，boot 设置 top-app/foreground 0-7、background/system-background/restricted 0-3、camera-daemon 0-7；这些是 cpuset 拓扑事实，不等同 UCLAMP/调度性能已验收。
- 既有 runtime 采样：`runtime-scan-01.txt` 记录 300 服务、19 HAL、VAB/OTA 状态、BT/UDC 等，但**没有** zram stats、swapon、cgroup memory/psi 值、lmkd 统计、实际 s2idle 计数/睡眠功耗/唤醒源，不能替代 #18 运行时结果。

## 2. 缺口与不能外推的点

1. 未在同一当前启动（MEDIA32+QMP01+PNO01）读回 `/sys/block/zram0/{disksize,mm_stat,comp_algorithm,mem_used_total,orig_data_size}`、`swapon --show`、`cat /proc/swaps`，无法确认 zram0 是否实际初始化、大小、压缩算法 lz4 与回退 lzo-rle 行为、是否发生 OOM/回收。
2. 未读回 `/sys/fs/cgroup/apps/memory.high`/`memory.swap.high` 实际值及是否由 `CgroupSetup` 正确创建、cgroup v2 层级、`memory.current`/`memory.pressure`、`/proc/pressure/{cpu,memory,io}`；不能只看 init 写入值推定生效。
3. 未做真实内存压力/长负载：缺前台应用+后台切换、低内存回收、lmkd kill 记录、相机/视频/浏览器等重负载下帧时间/温控/功耗与 zram 回收反例；不能用历史正常启动代替压力验收。
4. 未做实际睡眠/唤醒匹配：缺同启动 `suspend_stats`、s2idle 进入次数、failed suspend/wakeup source（尤其 USB/fp_wakesrc/触控）、断线/接线/无坞/带坞分条件记录与待机功耗；历史 `bluetooth`/Wi-Fi 短睡和带坞花屏属其他题边界，不能混算 #18。
5. `NoSwapUsage`/cgroup 提示、MGLRU/UCLAMP 现有历史记录来自旧版本窗口；当前最终镜像需同启动只读复核，不能拼接不同版本。

## 3. 离线裁定与下一步最小只读/安全验证

- 当前配置与 init 已具备 zram、MGLRU、UCLAMP、PSI、memcg high、cpuset 拓扑和 suspend 框架；**没有证据表明需要改配置**，也没有可离线确定的缺陷。保持原配置，不做无目标调参、不写 cgroup/内存策略、不强制休眠。
- 下一步（设备在线只读授权，保持静默）：
  1. 同一启动采集 `swapon --show`、`/proc/swaps`、zram0 参数/mm_stat、`/proc/pressure/*`、cgroup memory.high/swap.high/current/events、`dumpsys meminfo` 摘要、`getprop | grep -E 'zram|lowmem|lmk|dalvik'`、`/proc/last_kmsg`/pstore 仍按 #43；
  2. 只在安全测试窗口做低风险内存压力（不播放声音/不采集隐私/不打开真实用户数据），记录回收、lmkd、帧时间、温度/频率与 zram 行为；
  3. 真机睡眠另找安全现场，记录 s2idle 次数、唤醒源、失败设备、功耗和 USB/触控/Wi-Fi 边界；带坞/合盖仍禁测。
- 报告归档 `D:/capture/TB371FC-20261216-OpenCode/18-memory/memory-suspend-audit.md`，已同步 hub。
