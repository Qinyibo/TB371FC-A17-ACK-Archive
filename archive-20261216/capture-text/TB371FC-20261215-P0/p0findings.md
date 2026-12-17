## 最慢帧与因果边界

- bh1 的 Launcher 主线程和 RT 在设置前台时 cpuctl/cpuset 都为 foreground。主线程两控制器在上滑命令开始后约 86/76/75 ms 转 top-app，已早于离手。Jelly 为 78/70/87 ms。结束时两线程均为 top-app。cgroup_attach_task 为整组迁移记录，未为每个 RT 单发事件。概览来自桌面，起始已是 top-app。SystemUI 主线程维持 top-app。SF 主线程和 RenderEngine 为 foreground / system-background，允许 0–7。SF 为 SCHED_OTHER、nice -8，RE 为 FIFO 2，已有内核 RT effective uclamp.min 1024，仍多落小核。不能靠再加组下限解决。
- **设置返回 bh1 第二轮**。离手约 491 ms 后的 Launcher 326003 为 Full、SurfaceFlinger Scheduling，85.744 ms。对应 DrawFrames 70.941 ms，dequeueBuffer 69.249 ms，其中 waitForBufferRelease 69.229 ms。其间 SF composite 326074 用 65.109 ms，RE drawLayersInternal 63.70 ms → flushGL 62.975 ms → tc_flush 62.598 ms。RE 在 CPU2 连跑 63.77 ms。下一帧主线程 postAndWait 69.58 ms，Taskbar 71.73 ms。并发区间不能相加。此窗口 RE 单次 GPU 退休耗时最大 3.776 ms。第一轮最长 87.535 ms 的 319277 严重度 None，未算卡顿，但该轮 tc_flush 峰值为 93.24 ms。第三轮峰值 33.35 ms。现有切片只能定位到 Mesa CPU flush，不能凭此判定编译、等待或具体驱动函数。
- **多任务 br1**。三个最长卡顿帧 348231 / 351859 / 355273 为 51.981 / 36.704 / 52.962 ms，均含 App Deadline Missed。对应自身 DrawFrames 只用 2.28 / 1.72 / 2.28 ms，不能把同窗口全部等待归给该 token。以 348231 为例，前一笔 RT 348237 在 dequeue 等待释放 8.22 ms，主线程 postAndWait 7.21 ms，之后同一 RT 反复等释放。三轮峰值 24.74 / 14.18 / 17.67 ms。SF 348288 commit 1.753 + composite 5.516 ms 已越过 6.944 ms，实际 19.626 ms，GPU Deadline Missed。前后 348258/348399 为 SF Stuffing，12.613/12.556 ms。br1 卡顿中 19/48 同时报 App Deadline Missed 和 SF Stuffing。RE tc_flush 三轮峰值不超过 1.26 ms，不能套用设置场景的长尾结论。
- **切换与翻页**。as1 第三轮 586180 为 115.937 ms，SF composite 109.55 ms，RE tc_flush 103.78 ms，RT 等释放 97.60 ms。bs1 第三轮仍有 104.38 ms 的 tc_flush。Jelly 返回 bj1 三轮峰值 12.21/19.40/18.47 ms，另有 Display HAL、GPU Deadline Missed。bp1 的 32 个卡顿帧为 Display HAL 18、SF Scheduling 14，无 App Deadline Missed。实际 SF late / early / earlyGl 同为 5.944 ms，App 12.889 ms。2–3 ms 的假设不成立，SF 与 GPU 串行等待仍可能耗尽期限。
- br1 的 android.anim / android.display 运行在小核的比例最高为 7.2% / 0%，bh1 第二轮分别 13.8% / 19.5%，android.anim 单次可运行等待最高 9.83 ms。相关窗口没有与 60–100 ms 长停顿匹配的 Launcher 主线程长 Binder 事务。未取得 WM 锁持有栈，不能全面排除短锁、IO 或 fence。跟踪器有 systrace_parse_failure，bh1 计 14062，和 dpu_tracing_mark_write 条数相同，剔除该类标记作为归因依据。用 FrameTimeline、sched、可解析的 gfx/view 切片和 msm_gpu_submit_retired 交叉核验。*-causes.csv 中除 token 与 dur 外均是重叠区间或整轮峰值，逐条见 *-chain.csv 和 *-cause.csv。
- A 的设置/Jelly/横滑切换在输入后已有约 600 ms 的 LAUNCH 档位，policy4 2054.4 MHz、GPU 587 MHz。概览则确有 1766.4 → 710.4 MHz 的短票，B 一直保持 1766.4 MHz，概览卡顿仍变差。电流和跟踪频率均回落，但 bh1/br1 的节点快照在静止等待 5 秒后、距离手约 7 秒读取。其余八组约 5.1 秒。不可将事后快照写成正好第 5 秒。

## UBWC 边界与恢复

- QuickstepLauncher、FramebufferSurface、SecureCameraActivity 观察到 fourcc/mod 875708993/360287970189639681，即 QCOM COMPRESSED。SF 另列 compressed:false，判断采用实际 DRM modifier。并非每个 buffer 都压缩。p0rot.jsonl 记录 0→1→3→0、原生双向尺寸、四次 test/commit 失败均 0。每帧 1840/2944/2944/1840 个互异像素列，八个带区均有亮度变化。没有发现整半屏空白或重复列，截图不能覆盖 DSI 面板扫描和瞬时竖条。
- p0cam3.jsonl 及 .formats 显示安全相机后摄 48→108 帧，前摄 38→91→144，切回后摄 41 帧。预览 1280×960，格式 0x1，usage 0x130。拍照流计数 0，未保存私人照片，安全相机固定竖屏。相机进程读 vendor_tb_minigbm_prop 有 permissive AVC，不能当作 enforcing 通过。
- p0movie.start、movie-errors.log 第 55–57 行、p0crash.log、p0end.jsonl。Gallery3D 播放机内 h264_hwdecode_test.mp4，H.264 1080p30，音量 0。创建 c2.v4l2.avc.decoder 后，3030.126 s sphal 缺 mapper.minigbm.so，3030.127 s mediaserver SIGABRT，提示 gralloc-mapper is missing。系统重启该进程，服务已 running。/system/bin/mediaserver ELFCLASS32，/vendor 仅有 lib64/hw/mapper.minigbm.so。播放失败，未得到 Venus 出帧和格式证明。不能把此崩溃归因于 UBWC。
- dmesg 在 353 s 存在旧 dpu_crtc_disable timeout，早于本轮。当前采样未见新增同类或 modifier 失败。logcat 存在 SF getDisplayIdentificationData 失败、亮灭屏附近 Invalid present fence、BufferQueue legacy connect、Gralloc5 -32，非零错误。原始过滤记录为 *k.txt、*l.txt、movie-errors.log。
- 接手 51% / 3854 mV，结束 52% / 3902 mV、18.0 ℃、-342 mA，已息屏。top-app/foreground 均 0，nnapi-hal 原有 1.00 未动，UBWC 保留接手空属性，HWUI 和 RenderEngine 临时覆盖为空，旋转 free/0。首次定位锁屏网格、分次概览及四方向检查含操作和取证时间，个别亮屏段超过 30 秒；性能跟踪每段 20 秒。未改锁屏、凭据、音量和亮度。

## 提请审定的原生方案

1. 不合入此次性能投票。保留 BoardConfig.mk 既有 TARGET_USES_VULKAN 和 check-vendor.py 待审。暂不删除 device.mk:141 的 vendor.minigbm.debug=nocompression，待媒体阻断修复、真机画面复核后再删除该行及上行续行符并同步门禁，避免双配置。
2. 单独修复媒体 ABI。先查实际 system 产品来源。Android 17 源码 frameworks/av/media/mediaserver/Android.bp:78–102 默认 prefer32，build/make/core/android_soong_config_vars.mk:42 已接入 TARGET_DYNAMIC_64_32_MEDIASERVER。若本板构建 system，优先验证板级 BoardConfig.mk 设置该变量 true，由 mediaserver.zygote64.rc 选择 mediaserver64，并验证打包和运行 ELF。若 system 为外来预编译，板级变量不会修复已有二进制，需要协调同源 system。拒绝无依赖验证的 32 位 vendor 补库。原生 external/minigbm/Android.bp:79–82 msm 已定义 QCOM_DISABLE_COMPRESSED_NV12，msm.c:172–200、282–295 已按格式及软件访问分流。仅在证实特定 usage 花屏后，从 UBWC 候选移除对应 BO_USE_HW_VIDEO_DECODER / CAMERA_READ / CAMERA_WRITE / SW 标志并核显式 modifier 协商，保留线性组合，禁止把仅支持压缩的请求静默换成线性。
3. 下一性能实验优先用 CPU 采样拆 RE 的 tc_flush，配合 SF commit、GPU 完成、BufferQueue release 及真实 vblank。先对比已支持的板级渲染后端，不改共享 Mesa 或 framework。概览单独核对 frameworks/native/services/surfaceflinger/Scheduler/VsyncConfiguration.cpp:367–371 的 WorkDuration 是否启用，再决定能否测 earlyGl.sf.duration；不直接同时改 late 与 earlyGl。保持系统模糊和动画。
4. power/Power.cpp:61–66 将正时长上限设为 150 ms，PerfHints.cpp:12–14 的零时长才走 JSON。Sessions.cpp:63–81 的 ADPF_CPU 是独立 14 ms 脉冲。若后续证实限定场景有收益，才评审 power/powerhint.json 增加 TopAppUclampMin 指向 /dev/cpuctl/top-app/cpu.uclamp.min，值 30/0，默认 0、ResetOnInit，及 Power.cpp 仅对 INTERACTION 放开窗口并与零时长默认值统一，保留负值撤票和灭屏清票。先验证节点权限、与 LAUNCH/ADPF 仲裁、退出及静置。当前不推荐 450 ms 全局延长，也不追加 foreground 票。

## 五条自检

1. 读回、轨迹边界、焦点、恢复失败均阻断。media.codec 服务不存在后改查实际 C2 服务与崩溃日志，播放明确失败。
2. 本轮未替换生产配置或新增分支，无新旧双轨。
3. 临时诊断仅在本目录，真机经 adb 内存执行，未入镜像，未动工作树四处改动。
4. 用 Perfetto ready 通知、窗口状态、UI 事件和限时投票，定时仅用于采样、票长和静置，无固定等待猜就绪。
5. 记录实际迁核、帧尾、反例、撤票及静置回落。未禁动画、降分辨率、调低刷新、常驻提频或抬全局 uclamp。门槛未过。未构建、刷写、提交。

只读源码复核 DeepSeek 作业 eb67b9e77df041e88770c3c5eb46b117 已完成，隔离目录仅含五份 power 源文件，结论经本机核对。
