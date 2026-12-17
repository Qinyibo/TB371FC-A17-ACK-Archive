from pathlib import Path
import csv,json,math,statistics as st
def rows(p):return list(csv.DictReader(open(p,encoding='utf8')))
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def put(s):lines.append(s)
def row(*args):put('| '+' | '.join(map(str,args))+' |')
def hdr(*cols):row(*cols);row(*['---']*len(cols))
def pct(v,p):return round(sorted(v)[math.ceil(len(v)*p/100)-1],3)
lines=[]
put("""# TB371FC P0-B 第二轮 · 2026-12-15

**结论：B 显著改善过渡帧率，五项中仅翻页达到 ≤5%。不进入镜像固化。** 关键证据为 RE 同步销毁图形缓冲区的 CPU 栈，以及合成已足够快时仍出现的 SF Stuffing。两者需分别处理。真机 TB371FC-UNIT-A / A / HWUI01，源码 43cf89632b899f043456964bf66799f3e1880fba 加原四处未提交修改。原始证据与本报告同目录。

## 方法

- 复用 p0hot.py、p0.pb、p0b.py，同为 1840×2944、144 Hz、亮度 37、倍率 null/1/1、UBWC 开关保持空值。每组先预热一次，再独立测三次。A/B 都保持首轮 a 组的 top-app 30% 瞬态票，离手约 450 ms 后撤票。未延长 INTERACTION。未测去掉该瞬态票的等效结果。
- 对照为首轮 a 组，未重采。A 为一套调度策略，两个背景组 0–3，显示专组 4–7，含 SF、HWC 全线程。先建立显示组并迁入，再缩背景组，避免 cpuset 与 taskset 交集为空。无需把 system-background 内所有进程固定到大核。A 同时改变了背景组范围与显示链亲和性，无法分配两者各自贡献。
- B 保持 A，只把 SF late、early、earlyGl 的统一预算从 5.944444 变为 8.500000 ms，App 12.888888 ms 不变。144 Hz 帧周期仍为 6.944 ms，多帧流水线可提前启动合成。结果必须同时核真实呈现间隔，不能只看期限标签。A 后 B，未随机化，热身和缓存有影响。
- 输入至命令结束后 750 ms 间启动的 Launcher VRI SurfaceFrame（含 TX），Partial + Full，Unknown 仍在分母。场景顺序 p 桌面往返、h 设置上滑、j Jelly 上滑、r 桌面按 APP_SWITCH 进入概览、s 设置底部右滑切 Jelly 并验焦点。注入时间来自 /proc/uptime，非物理触感。每组 20 秒跟踪，亮屏另含解锁和验证。
- 呈现率取有效 VRI 的 display token 去重，关联有呈现记录的 SF 帧，以帧尾时间差计算 (N−1)/跨度。下表为三轮中位数，单位帧/秒。双向翻页内含约 300 ms 间歇，不代表连续滚动峰值。独立呈现率不能等同面板刷新率。*-present.json 保留每轮有效呈现数、呈现率、最大帧间隔；长间隔也可能来自场景静止。

## A/B 总表
""")
hdr('场景','首轮 a %','A 卡顿/帧','A %','B 卡顿/帧','B %','呈现率 A→B','B P50/P95/P99 ms')
sc={'p':'翻页','h':'设置返回','j':'Jelly 返回','r':'概览','s':'应用横滑'}
ns=[]
def rate(n):return st.median(x[2] for x in read(n+'-present.json'))
for k,label in sc.items():
 a,b='ra'+k,'rb'+k
 ns+=[a,b]
 ref,x,y=[rows(n+'-r2.csv')[0] for n in ('a'+k+'1',a,b)]
 row(label,ref['pct'],x['j']+'/'+x['total'],x['pct'],y['j']+'/'+y['total'],y['pct'],str(rate(a))+'→'+str(rate(b)),y['lat'])
ns.append('rbhc')
put("""
## 同动作第 1/2/3 次明细

大/中/小按 CPU 7 / 4–6 / 0–3 运行时间百分比。rbhc 为设置电流异常的独立复核，不混入主结果。flush 与 wait 是每轮窗口峰值，单位 ms，— 表示没有达到导出下限 0.3 ms 的对应切片。
""")
hdr('组-次','卡顿/帧','%','P50/P95/P99 ms','连卡','App miss','未知','呈现率','主线程','RT','SF','RE','flush','wait')
for n in ns:
 d=rows(n+'-r2.csv')[1:];m=rows(n+'-metrics.csv')
 for ext in ('state','idle'):
  x=read(n+'.'+ext)
  assert 'vsyncRate=144.00 Hz' in str(x[2])
  assert str(x[2]).count(('8500000' if n.startswith('rb') else '5944444')+' ns')==3,(n,ext)
  if ext=='state':assert x[3].split()==['37','null','1.0','1.0']
 assert len(d)==len(m)==3
 for a,y,z in zip(d,m,read(n+'-present.json'),strict=True):
  assert a['j']==y['j'] and a['total']==y['n']
  row(n+'-'+a['i'],a['j']+'/'+a['total'],a['pct'],a['lat'],y['run'],y['appmiss'],y['unknown'],z[2],a['L'],a['RT'],a['SF'],a['RE'],a['flush'],a['wait'])
put("""
## SF 预算及阻塞

按同一 token 完整配对 commit + composite 的原始同步切片，含不足 0.3 ms 的短项。配对数无需等于实际显示帧数。比较两种时限，避免仅因放宽预算造成假改善。Stuffing 用 SF 的 FrameTimeline 标记，分母为窗口内 SF 帧。时间均为 ms。
""")
hdr('组','配对','和 P50/P95/P99','最大','>5.944','>8.5','Stuffing/帧','tc_flush 峰值','waitForBufferRelease 峰值')
for n in ns:
 v=[float(x['sum_ms']) for x in rows(n+'-pairs.csv')]
 x=rows(n+'-r2.csv')[0]
 row(n,len(v),'/'.join(str(pct(v,p)) for p in (50,95,99)),max(v),sum(t>5.944444 for t in v),sum(t>8.5 for t in v),x['stuff']+'/'+x['sf'],x['flush'],x['wait'])
put("""
- A 概览 109 个完整配对峰值 4.080 ms，全部满足 5.944 ms，SF Stuffing 仍为 60/110。B 为 7/165，最长卡顿 873729 的窗口内 RT 等释放 33.04 ms，主线程 postAndWait 30.35 ms，存在交叠，不能相加。B 概览第二次还有 62.5 ms 的最长呈现间隔。
- B 横滑的 45.58 ms tc_flush 对应 RegionSampling 的 drawLayersInternal，时间约 4140.474 s，同期 SF composite 988130 为 32.05 ms。不能将每个 flush 都归给同一个可见帧。B 的剩余长尾并未消失。
- 旧 a 组的实际配对摘要采用了 ≥0.3 ms 的切片，本轮 SF 配对表以 *-pairs.csv 为准。Perfetto 仍有 systrace_parse_failure，详见 *-health.log，未用这些解析失败的 DPU 标记推断显示结果。

## 栈与线程

1. r2fp.perf 为用户态 cpu-clock:u 399 Hz、FP、20 s。3578.515056 s 处 tc_flush 114.563 ms，RE 在 CPU2 上 Running 116.327 ms，窗口内用户态采样为 0。r2dw.perf 改用 cpu-clock 299 Hz、DWARF、20 s，含内核态，和 Perfetto 共享 boottime。设备 libgallium_dri.so Build ID cd4f074f60549ad44d1822c0fb8efc57a0631acd，自带符号表。两次诊断均含三次设置返回和三次横滑，与性能 A/B 分离。
2. r2dw-flush.json 的 34 个 ≥3 ms 窗口有 165 个 RE 样本，165 个在 _tc_sync / tc_batch_execute，162 个经过 fd6_sampler_view_destroy / fd_resource_destroy，161 个经过 fd_bo_close_handle_drm，156 个含 __fput。特征链为 SkiaGL flushGL → eglCreateSyncKHR → st_flush → tc_flush → _tc_sync → 同步批处理 → 采样视图/资源析构 → DRM ioctl 关闭 BO → 返回用户态前的 task_work_run → __fput → dma_buf_release / msm_gem_free_object / put_pages / DMA 解绑与 shmem 页回收。各计数重叠。未命中 ir3_compile、util_queue_fence_wait、eglCreateImage。不是三选一中的编译、队列等候或导入本身。旧 bh1 没有当时的栈，93→63→33 ms 不能证明编译缓存，也不能确定每次释放数量。
3. DWARF 最长 74.77 ms 位于 ScreenCapture Task=39，22/22 命中 fd_bo_close_handle_drm 和 __fput。主显示 42.30、40.53 ms 两次也各 12/12 命中。只要源资源的最后一个引用在 RE 关闭，就可能在显示线程承受回收成本。无法从统计采样推出具体纹理、对象大小或每次完整耗时。
4. 逐线程策略及 nice、RT 优先级、uclamp、组与最近 CPU 见 r2base.threads、r2on.threads、r2post.threads，分场景调度见 *-sfcores.csv。SF 为 OTHER nice -8，RE、gdrv0 和三个 ir3q 均为 FIFO 2、nice -8、有效 uclamp.min 1024。r2dw 中 SF/RE/HWC 主线程小核占比 66.6/65.8/51.2%。gdrv0、ir3q 在这些窗口没有正运行时间，不编造核占比。A/B 实际运行的 SF、HWC 线程在 0–3 占比全为 0。调度变化仅证明整套分组有效，未证明背景组收紧独立有效。

## 静置回落

最后一轮交互为起点至命令结束后 450 ms，静置为命令结束后 4–5 秒，CPU 按 policy0/4/7 的频率轨迹时间加权，单位 MHz。GPU 为交互采样峰值→静置快照。MM8013 为三次交互读数中位数→快照，mA，正值放电。不是外部输入功率。所有快照 top-app/foreground 为 0/0，CPU 下限 300/710.4/844.8 MHz，GPU 305 MHz。频率回落不等于已经测得 WFI 驻留。
""")
hdr('组','快照 s','交互 CPU','静置 CPU','GPU MHz','MM8013 mA','℃')
for n in ns:
 p,t,f,g,gp,gi,ca,ci,temp=read(n+'-r2idle.json')
 row(p,t,f,g,f'{gp}→{gi}',f'{ca}→{ci}',temp)
put("""
rbh 首测 516→539 mA 未通过，最后一次交互单独为 779 mA。复核 rbhc 为 511→320 mA，+6/+7/+8 s 分别 349/306/277 mA，20/392 卡顿（5.10%）。保留首测，不能用复核覆盖。SOC 52%，本轮温度区间见表。

## 64 位 Venus 负面边界

app_process64 直接 MediaExtractor → c2.v4l2.avc.decoder → SurfaceTexture/Surface → EGL updateTexImage。使用现有 h264_hwdecode_test.mp4，1920×1080、30 fps，音轨未播放。先做 180 帧，再跑完整 90 秒媒体内容，离屏快速解码 8.635 秒，EOS、2700/2700 帧、2700 个时间戳逐帧一致。r2v3.live 记录 C2 PID 对应服务的 fd 7 → /dev/video0，驱动 qcom-venus-decoder，SF 有 QCOM COMPRESSED modifier，vendor.minigbm.debug 为空。r2v3.log、.codec、.dmesg 记录结果。Mesa 仍报 DRM fd 同一性检测 Timer expired，CCodec 有输入大小提示。只证明启用 UBWC 的系统与 64 位硬解 Surface 共存，不证明 NV12 本身压缩、像素逐帧正确或面板长播；minigbm 的 msm 配置仍禁压缩 NV12。未碰 system_a 或旧播放器。只生成临时诊断 DEX，首次二进制流哈希不符被阻断，改 Base64 后逐字节核验，退出时删除设备临时文件。

## 原生方案与收尾

- 拟在 aosp17/device/lenovo/tb371fc/rootdir/init.tb371fc.rc:30–31 移除 b6b1304eb 对两个背景组放宽的配置，确认平台原始值确为 0–3，否则板级明确设置。由板级 libprocessgroup task_profiles 和 cpuset 原生配置建立 4–7 的 display 组，对 SF 与 hwc3-service.drm 进程及派生线程生效。必须核查 SF 独立设置调度组和 Binder 新线程覆盖，不能只绑主线程或改全局 HighPerformance。恢复时分别还原原本属于根组和 system-background 的线程。
- frameworks/native/services/surfaceflinger/Scheduler/Scheduler.cpp:965 默认选 PhaseOffsets。仅设置 earlyGl.sf.duration 无效。先在默认属性下验证 1047 返回不支持，再临时启用 debug.sf.use_phase_offsets_as_durations，按 SurfaceFlinger.cpp:8607 的 1047 接口加载 8500000/8500000/12888888 ns，逐组前后回读。无需重启 SF。永久方案仅建议在审定后验证 device.mk 产品属性 debug.sf.use_phase_offsets_as_durations=true、debug.sf.late.sf.duration=8500000、debug.sf.late.app.duration=12888888，early 与 earlyGl 由 VsyncConfiguration.cpp:365–375 默认继承。检查属性分区归属及所有刷新档，不把 144 Hz 数值未经验证地推广全档。ro.surface_flinger.max_frame_buffer_acquired_buffers 为 SF 构造时读取的只读项，默认 2，未修改。
- 未试 SkiaVk。实栈指向释放而非编译或跨栈导入；SF VulkanInstance.cpp:108 的引擎 android platform 不命中 00-turnip-defaults.conf 的 android framework 二队列规则。SF 重启还会重启 zygote。本轮选窗口作为唯一 B 变量。保留 BoardConfig.mk 已有 Vulkan 改动待审，不改 powerhint.json、Power.cpp，不把试验瞬态投票直接固化。
- 下轮优先分离瞬态票贡献，针对外部 BO 最后引用的释放时点查明每次关闭的数量、大小、引用和 fence 生命周期。板级 minigbm 先核导入缓存与释放归属，避免无证据修改共享 Mesa、跳过同步或延迟释放造成内存堆积。当前无全场景达标组合，暂缓构建与刷机。
- 五条自检：失败中止并记录；未引入生产双轨；脚本仅在采集目录；按采样就绪通知、UI 和 Surface 回调同步；保留未达标及异常电流，不改动画、分辨率、刷新、温控、常驻频率和全局 uclamp。无 ROM/内核编译、分区刷写、Git 提交。四处脏改保持。恢复原 5.944444/12.888888 ms、清空临时属性、32 线程恢复、两背景组 0–7、无残票。结束时息屏，随后检测到电源键唤醒与人工输入，停止操作。
- DeepSeek 静态审核作业 90012b457d48456112bf7c83ad2c2ef6 因 TRUNCATED_OR_FILTERED 失败，本地接手核对 u_threaded_context.c:742、760、3663 及真实采样栈。没有采用不完整输出。
""")
s='\n'.join(lines)
Path('P0B-R2-20261215.md').write_text(s,encoding='utf8')
old=Path('P0B-20261215.md')
p=old.read_text(encoding='utf8')
assert p.lstrip().startswith('# TB371FC P0-B 热测回执')
old.write_text(s+'\n---\n\n'+p,encoding='utf8')
