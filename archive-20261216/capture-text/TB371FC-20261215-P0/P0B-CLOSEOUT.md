# P0-B 实机复核 · 2026-12-15

## 版本和边界

TB371FC-UNIT-A / TB371FC / spinel / kona / _a。P0B01 本地提交 da7cd7de08d6a8163a8ff538f02130cd55bc18a6，共 10 个文件，未推送。vendor_a 前 109228032 字节 SHA-256 为 396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e。原验收见 P0B01-REPORT.md、p01-flash.log、p01finalgate。两份受保护的 sepolicy 文件全程未暂存。归档交接 P0B01-Gemini.md 已通过 sync_handoff.py queue 入队，PowerShell 策略禁止直接运行 ps1。

## 面板、开关和渲染

- 编译输入 /mnt/aosp17/tb371fc-p0-clock-1215/clock/src/drivers/gpu/drm/panel/panel-novatek-nt36523.c:1177，tb371fc_modes 依次为首选 144、120、60。时钟 kHz 及总行列为 1030248÷3490÷2050、858540÷3490÷2050、858540÷3490÷4100。card0-DSI-1 的 modes 只给三个同名 2944×1840，见 close-events.txt。close-sf.txt:47–50 给出 SF id 0/1/2、HWC 2/3/4、group 1/2/3。close-display.txt:68–71 的竖屏逻辑 id 1/2/3 对应 1840×2944，均无 72 Hz。显示驱动和框架输入摘要见 close-source.sha256。
- 测量使用 3 次锁屏快捷设置展开和收起，抓取 drm_vblank_event 的硬件 time，仅取 seq 连续的相邻对。rate-*.sf、.disp、-vblank.csv、-raw.pftrace 为各档记录，采集流经 Windows ADB 文本管道时 LF 被转换为 CRLF，close-stats.py 先验证全流再逆转换供 Perfetto 解析。全部 high_prec=1。下表间隔超出标称 ±0.5 ms 的连续对均为 0。非连续样本未当作硬件丢帧。

| Hz | 事件 / 连续对 | P50 / P95 ms | 8.5 ms 通知栏卡顿 | 5.944444 ms 对照 | SF 层卡顿率 8.5 / 对照 |
|---|---|---|---|---|---|
| 60 | 378 / 359 | 16.66665 / 16.66969 | 38/188 | 102/141 | 11.39% / 7.74% |
| 120 | 512 / 497 | 8.33333 / 8.33620 | 41/368 | 121/269 | 8.79% / 17.31% |
| 144 | 587 / 565 | 6.94448 / 6.94662 | 71/400 | 138/315 | 17.43% / 23.10% |

每个动作起点后 1 s 内的 FrameTimeline Partial + Full。对照仅以 SF 1047 改 SF 时长，App 保持 12888888 ns。60 Hz 复检 38/187，SF 20/198，SF 层仍有 Display HAL 和 GPU deadline miss，不能保证低档无回归。锁屏 120 额外复检时机主解锁导致 UI 同步超时，retest-120 不计入。原始 rate-*、ctrl-*、close-ret.txt、close-control.txt 与桌面测试分开统计。

- 实点设置 → 显示 → 流畅画面，文字上限 144 Hz，只有开关，无 120 独立按钮。TB371FCSettings 只提供 config_show_smooth_display，PeakRefreshRatePreferenceController.java:109–118 只写 peak，开 Infinity、关 60。原 min=144，点关后 peak=60 但物理与渲染仍 144。DisplayModeDirector 取 max(min,peak)。移除最低值后关确为 60，开转为物理 144、renderRate 48。两值全清也复现，默认渲染上限为 60，48 是 144 的整数分频。见 close-settings2.xml、ui-{forcedoff,unforcedoff,unforcedon}.log、freset-default.disp、freset-default.sf。120 通过临时设置 min=peak=120 核验。原有 144/144 仅保证这台机持久锁档，不能代表清数据后的出厂行为。

## 触控

/mnt/aosp17/tb371fc-p0-clock-1215/clock/oot/touch/nt36xxx.c:733、1425、1462–1465、1560 与 board75.dts 的 novatek,super-resolution=10。IRQ228 NVT-ts-spi，GPIO68，允许 CPU0–7，有效 CPU0。close-awake.txt:132–144、263–337、close-events.txt、close-device.txt 为依据。NVTCapacitiveTouchScreen，event3，bus 001c，vendor/product/version 均 0000，input/ts，descriptor 4d66f665abaf83d5d35852472ba90bd54ccd79ae。ConfigurationFile 为空，/vendor/usr 不存在。亮屏 DIRECT / TOUCH_SCREEN / OrientationAware，原轴 0..18400、0..29440，0.1000×0.1000，精度 10.001/10.000，1840×2944，pressure 0..1000 ×0.001，TouchMajor 0..255，size 0.004，10 槽，无轴交换。灭屏 DISABLED 的单位矩阵不能用来判断坐标。ViewConfiguration.java:646/652 取框架 8dp，340dpi 下为 17px，分页 34px。未发现需补 IDC 的轴偏差，未测物理预测误差。
 
机主操作期间只采 SYN_REPORT 时间戳。close-syn2.txt 共 642 条，641 个间隔中 522 个在 4.167±0.5 ms，87 个在 8.333±0.5 ms，31 个大于 20 ms。对应连续活动时约 240 和 120 Hz，非固定采样率。ADB 注入 MOVE 不作为物理报点。见 close-syn-stat.txt。

## 队列定位与候选

AOSP 17 QPR2 本机 frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp:545 默认 max_frame_buffer_acquired_buffers(2)，DisplayHardware/{LegacyFramebufferSurface,FramebufferSurface}.cpp:76/62 以 n−1 设置合成目标消费者，DisplayDevice.cpp:79 和 SF:1048 也用于缓存容量。改 3 会使合成目标上限从 1 到 2，无强制多排一帧的逻辑，也不能承诺零额外排队延迟。Launcher 的 libs/gui/BLASTBufferQueue.cpp:219、1636 走 getMaxAcquiredBufferCount 和释放通知。SF:10033–10078 根据 ceil((App+SF)/period)−1 和独立 min/max_acquired_buffers 约束计算，144 Hz 下 21.388888 ms 对应 3。两队列无直接等价关系。

原 P0B01 六组轨迹按动作开始至结束后 750 ms 重新查。close-queues.txt 每行依次为 SF dequeueBuffer、SF FramebufferSurface 子段、SF waitForBufferRelease、Launcher RT waitForBufferRelease 的次数和最长 ms。关闭/概览/横滑 SF dequeue 最长分别 0.083/0.063/0.051 ms，SF 等释放均为零次。Launcher RT 关闭 11 次最长 7.042 ms，概览 24 次最长 43.476 ms，横滑零次。未能复现题述关闭单次 12.45 ms，未混入动作窗口外等待。原 P0B01-REPORT.md:79 记载关闭 GPU 7.85 ms、横滑 tc_flush 40.03 ms。不给 framebuffer 上限加 1。

close-device.txt 显示 ro.surface_flinger.enable_layer_caching、debug.sf.enable_layer_caching 及桌面 opt-in 皆空，frontend_caching_v0 关闭，desktop rollout 虽开启但缺 opt-in。SF:566–571 默认 false，--planner 回读 Planner is disabled。

P0B02 离线镜像 vendor-p0b02.img，109228032 字节，SHA-256 ca10095752ab32e8abe941327f2f06e9c4e20972761b2f3328781c629e6f41a8。仅 TB371FCFramework 增加 config_defaultRefreshRate=144。p02-rro.patch 已 git apply --check，独立目录 /mnt/aosp17/tb371fc-p0b02-1215，无工作树改动。AOSP manifest_fixer、aapt2、zipalign、apksigner 生成，签名证书与原版相同，manifest 与 power_profile 二进制不变。基于原镜像增量重制，非全树冷编。p02delta.log 仅 overlay/TB371FCFramework.apk 不同，权限标签一致。p01resources.log 缺目标项作为反例，p02resources.log 为正例。p02gate/check.tsv 290 项，47 review，0 阻断，115 个模块匹配 p01live.tsv，6622 imports 无 CRC 阻断。p02checked.log 674 项 0 unlabeled。p02vintf.log 为候选 vendor 与 P0B01 冷启导出的其余分区元数据 COMPATIBLE。未将离线门禁计为实机通过。

DeepSeek 只读方法复核 7254d38ad32820a87228cfe16fbc5782 已完成。保留未匹配样本的缺测状态，不以缺样为零。

## 桌面同口径复测

gear48 是流畅开关开启、清最低值后实测的渲染分频，不是独立面板档。old60、old120 为 SF 1047 只改三组 SF 预算到 5944444 ns 的运行时对照，不是旧 ROM。每组执行相同三轮呼出、向上回弹、关闭。18 个图标都在首屏。以 Launcher VRI 含 TX，在注入开始到离手后 750 ms 内统计 Partial + Full。呈现率按唯一实际 SF 呈现帧首尾跨度，三轮中位。MOVE 发布→呈现按事件 ID、同帧 doFrame、RT 和 SF token 关联，P50 为最近秩，非指尖到光子。close-draw-results.txt 含分母、样本数、P95、RT 等释放及静置回落。Perfetto 仍有 systrace_parse_failure，未以无法解析的标记判定。60 首次预热未进入抽屉，弃用该次，后续先确认 HOME 完成。

| 组别 | 卡顿率 % 呼出/回弹/关闭 | 实际呈现 fps | MOVE P50 ms |
|---|---|---|---|
| 60 对照 | 45.78/40.24/20.83 | 30.0/30.0/31.1 | 130.52/101.04/133.72 |
| 60 当前 | 6.48/1.90/6.06 | 55.1/58.2/57.1 | 52.90/36.64/36.06 |
| 120 对照 | 25.58/18.72/25.32 | 89.2/100.8/65.5 | 51.08/34.41/91.14 |
| 120 当前 | 2.40/1.01/8.77 | 118.3/118.2/111.0 | 36.38/28.50/36.48 |
| 144 面板降到 48 渲染 | 9.20/11.90/11.11 | 48/48/48 | 61.21/40.83/40.48 |
| 144 当前 | 3.45/1.27/6.87 | 138.5/142.2/123.4 | 27.30/27.12/26.96 |

对照显示 8.5 ms 在两档抽屉样本均减少卡顿和延迟，无固定降半帧率，但离无掉帧仍有距离。尤其 60、120 关闭最长 RT 等待 31.976、21.117 ms。48 渲染时三动作虽无 RT 长等待，却出现明显的跟手度损失。单改默认渲染上限无法证明能缓解锁 144 的 RT 阻塞。

## 144 Hz 图层缓存独立热测

SF:8435 事务 1040 仅切换 layer caching，Output.cpp:149 创建或移除 Planner。各组使用相同 8.5 ms 和 144/144，未强制性能票。cach144.on、cach144.idle.planner 确认启用并创建 32 个缓存集合，*.off 确认恢复 disabled。close-cross-results.txt、close-draw-results.txt 为三轮合计，离手 5 秒后 top-app / foreground uclamp 均归零，CPU 下限 300/710.4/844.8 MHz，GPU 下限 305 MHz。

| 场景 | P0B01 关 | 缓存开 | MOVE P50 ms 关 → 开 |
|---|---|---|---|
| 呼出 | 8/232 3.45% | 7/234 2.99% | 27.30 → 26.89 |
| 回弹 | 3/236 1.27% | 12/232 5.17% | 27.12 → 40.87 |
| 抽屉关闭 | 9/131 6.87% | 7/128 5.47% | 26.96 → 26.92 |
| 概览 | 18/151 11.92% | 18/152 11.84% | 按键无 MOVE |
| 横滑 | 24/228 10.53% | 24/233 10.30% | 无直接匹配 |
| 设置返回 | 20/390 5.13% | 23/387 5.94% | 无直接匹配 |
| Jelly 返回 | 25/390 6.41% | 21/380 5.53% | 无直接匹配 |

抽屉基准为本轮 gear144，后四项引用同次启动较早的 p01r/s/h/j 轨迹。跨应用补充口径为 swipe-up 监视器首 MOVE 后首次新 Launcher 帧呈现，非同帧 token 指标。设置/Jelly/横滑中位 92.99/88.43/106.96 → 92.49/108.36/112.31 ms，详见 close-response.txt。开启缓存时回弹 MOVE 慢 13.75 ms，关闭等待峰值从 6.348 到 11.539 ms，概览和横滑卡顿帧数未减。淘汰缓存，不写属性。切换附近出现 SF getDisplayIdentificationData failed 见 cacherl.txt。

## 判决、重启和供电

本轮仅 P0B01 有本地提交。P0B02 的默认刷新率修复与已锁 144 的等待无可证收益，48 渲染时没有 Launcher RT 等待，锁回 144 时等待仍在。framebuffer=3 也未命中实测瓶颈，缓存热测已判负。按机主的条件未进入 TWRP 写入步骤，未做无依据的候选冷启对比或第二次提交。P0B02 保留在离线目录。未写 system_a 或其他分区。当前两份 sepolicy 仍未暂存，SHA-256 分别为 ea4d2559cf550944988d8812730c3df974d9828ba52e513009fffde0647e122a 和 fe75bb4355c6ee902c5354dee436dcadde21e3962332781d2fcd9a70bed7324c。

恢复原有 min/peak 144.0 和 SF 参数后执行一次 adb reboot。ADB 不支持串接 wait-for-disconnect 与 wait-for-device，断连后独立等待设备及 sys.boot_completed。boot ID 6011eb89-23de-41ed-aecc-87c4d69c6dbf → eb3f72ac-26cb-431b-a2e4-3177ccb8e246。close-reboot.log、close-late.txt 记录开机后 13.14 和 45.84 秒两次 144/144，物理、渲染均 144，三组 8500000 ns，缓存关闭，vendor_a 前 109228032 B 精确回读 396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e。重启后未重写档位或注入预算。boot-144-vblank.csv 共 872 个高精度事件，852 连续对 P50 6.94438 ms、P95 6.94672 ms。重启后线程号已变，冷启这组仅使用显示档位和硬件间隔。

close-asleep.txt 在启动后 51.76 秒确认 Asleep，两个 uclamp.min 均为 0。MM8013 Charging，49%，19.4 °C，3.866 V、−0.325 A，电池净充入约 1.26 W。pm8150b-usb-observed 在线，TCPM 报 5 V、0 A，smb1396-cp 离线。不能据此推算 USB 口输入功率或快充能力。

下一步应将默认上限修复与锁 144 的性能实验拆开验收。低档关闭仍有等待，优先追 Launcher BLAST release fence 到 SF 显示 token 的对应关系，横滑另查 tc_flush。未达到全场景 ≤5%。
