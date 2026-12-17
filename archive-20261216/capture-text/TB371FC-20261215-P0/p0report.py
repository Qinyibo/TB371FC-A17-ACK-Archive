from pathlib import Path
import csv,math,json,statistics as st
out=[]
def row(*args):out.append('| '+' | '.join(map(str,args))+' |')
def title(s):out.extend(['',s,''])
def header(*args):row(*args);row(*['---']*len(args))
names={'p':'桌面左右翻页','h':'设置上滑返回','j':'Jelly 上滑返回','r':'桌面进概览','s':'设置横滑切 Jelly'}
title("""# TB371FC P0-B 热测回执 · 2026-12-15

**未过。** 延长 INTERACTION 只改善部分场景，桌面、概览回退。保留现有源码，不固化新投票。Surface 播放另有 32/64 位阻断。

TB371FC-UNIT-A · A 槽 · HWUI01 · 43cf89632b899f043456964bf66799f3e1880fba 加已有四处脏改。1840×2944 竖屏，面板 144 Hz，亮度 37，原始动画倍率 null/1/1。前一候选中 vendor.minigbm.debug 为空，保持现场。每组 1 次预热、3 次动作。先 B 后 A，未随机化。翻页用双向 310 ms，返回为底部上滑 240 ms，概览沿用 APP_SWITCH，另有底边右滑 260 ms 从设置切到 Jelly 并验证焦点。注入端 /proc/uptime 约 10 ms 精度，未测物理触摸至可见响应。

A 在交互期将 top-app cpu.uclamp.min 调至 30%，B 另用已验证的 IPower V7 setBoost(INTERACTION,150)，每 100 ms 续票至检测到输入命令完成后约 450 ms。离手取命令结束近似，检测粒度 100 ms，最后一次频率票还会自然过期。未改前台、GPU 上限、CPU 常驻策略。每次撤票后实读 0。分组文件 a/b + p/h/j/r/s + 1。A/B 都有同种采样，B 多出 IPC，均有跟踪开销。

复用同一 schedule.cfg 的 sched-ref → sched-30，设置 102/244 (41.80%) → 73/300 (24.33%)，概览 51/104 (49.04%) → 59/105 (56.19%)。旧 30 为整段 top-app 票，未重跑。旧 hwui-compressed 的 3.84% / 51.93% / 51.92% 来自不同跟踪配置，不混为本轮对照。

## 合计与分次明细

沿用 frame_stats.py，选输入起点至命令完成后 750 ms 内开始的 Launcher VRI SurfaceFrame，含 TX，Partial + Full，Unknown 留在分母。分位数按帧合并取最近秩。耗时是 FrameTimeline duration，非显示间隔。各核顺序 7 / 4–6 / 0–3，按线程运行时间加权。""")
header('场景','文件','卡顿/帧','%','P50/P95/P99 ms','主线程大/中/小 %','RT 大/中/小 %','SF 大/中/小 %','RE 大/中/小 %','SystemUI 大/中/小 %')
details=[];idle=[]; stats=[]
for code,name in names.items():
 for variant in 'ab':
  n=variant+code+'1'
  def rd(t):return list(csv.DictReader(open(n+'-'+t+'.csv',encoding='utf8')))
  def j(t):return [json.loads(l) for l in Path(n+'.'+t).read_text(encoding='utf8').splitlines()]
  c=rd('cores');frames=rd('p0frames');ev=rd('events');marks=j('jsonl');votes=j('votes')
  check=j('state')[0]
  assert 'vsyncRate=144.00 Hz' in str(check[2]) and check[3].split()==['37','null','1.0','1.0']
  assert len(marks)==len(votes)==3 and all(v[2].split()[2:4]==['0.00']*2 for v in votes)
  def cores(thread,i):
   d=[r for r in c if r['thread']==thread and (not i or int(r['i'])==i)]
   return '/'.join(f"{sum(float(r['ms'])*float(r[k]) for r in d)/sum(float(r['ms']) for r in d):.1f}" for k in ('big','mid','little'))
  def cs(i):return [cores(t,i) for t in ['L','LRenderThread','SF','SFRenderEngine','UI']]
  allf=[]
  for r,(_,i,a,b,_) in zip(rd('metrics'),marks,strict=True):
   ff=[r for r in frames if a<=float(r['start_s'])<b+.75 and 'VRI-com.android.launcher3/' in r['layer_name']]
   assert len(ff)==int(r['n'])
   allf.extend(ff)
   details.append([n+'-'+str(i),r['j']+'/'+r['n'],r['pct'],'/'.join(r[k] for k in ('p50','p95','p99')),r['run'],r['appmiss'],r['unknown'],*cs(i)])
  d=sorted(float(x['dur_ms']) for x in allf);m=len(d);z=sum(x['jank_severity_type'] in ('Full','Partial') for x in allf)
  row(name,n,f'{z}/{m}',f'{100*z/m:.2f}','/'.join(str(d[math.ceil(p*m)-1]) for p in (.5,.95,.99)),*cs(None))
  v=j('idle')[0][0].split()
  assert v[2:7]==['0.00','0.00','300000','710400','844800'] and v[10:12]==['305000000']*2
  f=[]
  for cpu in '047':
   h=[(int(x['ts'])/1e9,int(x['val'])/1000) for x in ev if x['name']=='cpu_frequency' and x['cpu']==cpu]
   def mean(l,end):
    assert h[0][0]<l and float(frames[-1]['trace_end'])>end
    return round(sum(max(0,min(end,u)-max(l,t))*freq for (t,freq),(u,_) in zip(h,h[1:]+[(float(frames[-1]['trace_end']),None)]))/(end-l))
   f.append((mean(a,b+.45),mean(b+4,b+5)))
  cur=st.median(int(x.split()[-1])/1000 for _,ss,_ in votes for x in ss)
  idle.append([n,round(float(v[0])-b,2),'/'.join(str(x[0]) for x in f),'/'.join(str(x[1]) for x in f),'/'.join(str(round(int(val)/1000)) for val in v[7:10]),f'{cur:g} → {int(v[12])/1000:g}',v[13],int(v[15])/10])
  stats.append((n,[(r['i'],r['top_ms'],r['min4']) for r in rd('causes')]))
title('### 30 次动作')
header('文件-次','卡顿/帧','%','P50/P95/P99 ms','最长连卡','App miss','未知','主线程','RT','SF','RE','SystemUI')
for r in details:row(*r)
title('''### 最后一轮交互至静置

CPU 按 policy0/4/7，MHz，Perfetto 频率变化按时间积分，交互为最后一轮输入至完成后 450 ms，静置为完成后第 4–5 秒。单次 adb 读取会唤核，另列现场快照。每组静置快照均为 top-app/foreground 0/0，CPU 下限 300/710.4/844.8 MHz，GPU 下限和当前均 305 MHz。B 触发过 490 MHz，LAUNCH 期可为 587 MHz。MM8013 为交互期读数中位数至静置单次净电流，正值放电，负值充电，不代表 USB 输入功率。''')
header('文件','快照距离手 s','交互 MHz','第 5 秒 MHz','快照 MHz','mA','SOC %','℃')
for r in idle:row(*r)
title('### 调度转换和实际投票')
header('文件','次','Launcher 转 top-app，距输入起点 ms','policy4 下限，每约 100 ms 一点，截整 MHz')
for n,rows in stats:
 for r in rows:row(n,*r)
Path('P0B-20261215.md').write_text('\n'.join(out)+'\n',encoding='utf8')
