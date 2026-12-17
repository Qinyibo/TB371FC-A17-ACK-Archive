# #11–#17 流畅度、刷新率与图形能力 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号）
- 类型：纯离线证据/产品配置核对；未操作设备、未注入手势、未播放、未改 Launcher/framework/刷新率/GPU 配置。
- 证据：V3.8 #11–#18 条目；`D:/capture/TB371FC-20261215-P0/Launch01/`、`Frames-SF01/`、`Prime01-Gemini.md`、`settings-gl/`、`settings-vk/`、`webgl/webvk-frames.csv`、`P0B-*`、`TB371FC-20261214-SMOOTH/`；产品 `aosp17/device/lenovo/tb371fc/device.mk` 与 `TB371FCSettings/Launcher/...` RRO。

## 逐项核对与缺口

| 题号 | 已核事实 | 仍缺的决定性证据 | 裁定/下一步 |
|---|---|---|---|
| #11 最近任务中部横滑晚呈现 | WR01 记录 22/318、24/342 晚呈现，最长连续 2，144Hz vblank 6.9444 ms；晚呈现不等于丢帧；旧 tc_flush 7.016ms 峰值在 WR01 未重现（最长 0.450ms）；Frames-SF01 有 frametimeline/binder/fence 采样与空采样 traced_chunks_discarded=3 的边界记录。 | 当前最终镜像同场景多次完整采样与逐帧归属：FrameTimeline+Binder+dma_fence wait/signaled+msm_atomic_commit_tail/DPU flush/kickoff/vblank；分 GPU 完成/HWC 排队/错过 latch/Buffer Stuffering；目标 ≤3% 晚呈现且不连续漏帧。 | 不改 Launcher/调度/刷新率；需设备在安全现场做真实手势采样，历史数据仅作基线。 |
| #12 最近任务边缘回弹无法接管 | Gemini 13-Recents-Edge-Retouch 已离线区分 PagedView 二次 DOWN 抢占/MOVE 消耗与 RecentsView TranslateEdgeEffect/dampedScroll；主轴 1840，552→452 与函数 85→74 仅为离线算例，不能当实测拖 100 仅动 11。 | 需真人安全 UI 手势：按住、反拖约 200px、末段点击两端、确认上游控制器/DOWN 接住/移动归零/实际显示；未取得实时证据不改 Launcher。 | 保持不改 Launcher；禁止全局关动画或放宽误触；需现场/授权。 |
| #13 应用启动动画顿挫/位置跳变 | `Launch01/` 旧设置抽屉点图标两轮记录：32 条 4 late/9 dropped，29 条 3 late/6 dropped；最早点击后约 320ms 发 Home；宽度 503.67→1037.74 等快照不能单独证明错位。 | 至少三次完整动画，按 drawable/leash/clip/矩阵/上屏区分应用、任务栏、QuickstepTransitionManager、Shell；仅安全测试界面可自动注入，需真机现场。 | 不改动画/系统策略；等待安全界面与现场。 |
| #14 持续性能 | `Prime01` 记录 CPU7 LUT 3187200 kHz 补 OPP，CPU7 读数 2841600→3187200，schedutil 可回 844800；未改温控/电压/调频策略；历史性能基线覆盖有限，不能代表长负载。 | 热稳期频率/帧时间/调度/内存回收/功耗，长负载（含大应用/游戏）与温度曲线；需安全测试应用和长时间现场，不在无人时自动压力播放/发热。 | 保持不改调度/温控；需受控长负载。 |
| #15 显示侧 SMMU 成组错误 | V3.8 要求按 SID/cb/IOVA/plane/FB/映射与释放对齐显示切换判来源；当前没有新同轮完整 SMMU 映射释放与显示切换事件关联证据。 | 同次启动的 SMMU fault/IOVA 映射/释放、plane/FB 生命周期、显示切换时序与内核日志，安全复现并保留首个异常；不猜测性改 map/release。 | 不修改显示/SMMU 代码；需安全现场/专项 trace。 |
| #16 高刷入口与策略 | 已核 TB371FCSettings 开关/`config_show_smooth_display=true`/`peak_refresh_rate=144.0`，60/120/144 档存在，72 不在当前列表；系统 RRO 与策略入口有记录。 | 入口是否在真实 UI 可见/可操作（需解锁与截图）、切换后应用/系统策略是否落实、各应用实际帧率/触控/功耗与回落；不能用配置值代替行为验收。 | 不改系统设置/刷新率策略；需机主现场。 |
| #17 GLES 3.2 / Vulkan 1.3 能力边界 | `device.mk` 声明 `ro.opengles.version=196610`（GLES 3.2）、`ro.hardware.vulkan=freedreno`，Vulkan 1.3/level1/compute fragment；有 settings-gl/vk、webgl/webvk 采样历史。 | 应用装载、Vk/GLES Profiles、格式能力、同步/队列提交、兼容性与真实应用回归；需真机应用/安全测试界面与完整驱动报告，不能仅凭 ro 属性或片段采样宣称通过。 | 不改 GPU/声明；需应用/真机现场核验（#17 不以声明代替）。 |

## 离线裁定

- 产品侧能力声明保持现状；未找到可离线确定且安全的最小修改，不改 Launcher、动画、刷新率、调度/温控、GPU 或显示驱动。
- #11/#13/#14/#16/#17 需真机手势/应用/长负载/现场采样；#12 需真人边缘手势；#15 需显示切换与 SMMU 同轮 trace；均按阻塞等待安全现场或专项授权。历史测量仅作基线，不拼接为当前最终镜像通过。
- 报告归档 `D:/capture/TB371FC-20261216-OpenCode/11-17-ui-graphics/ui-graphics-offline-audit.md`，已同步 hub。
