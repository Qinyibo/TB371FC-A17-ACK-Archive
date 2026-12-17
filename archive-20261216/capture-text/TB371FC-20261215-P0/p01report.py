from pathlib import Path
import json,csv,statistics as st,math,collections as co
def js(path):return json.loads(Path(path).read_text(encoding='utf8'))
def jl(path):return [json.loads(l) for l in Path(path).read_text(encoding='utf8').splitlines()]
def read(path):return list(csv.DictReader(open(path,encoding='utf8')))
def pct(v,p):return round(sorted(v)[math.ceil(len(v)*p/100)-1],2)
s=[]
def row(*a):s.append('| '+' | '.join(map(str,a))+' |')
def hdr(*a):row(*a);row(*['---']*len(a))
def text(t):s.extend(['',t,''])
names={'page':'翻页','backhome':'设置返回','jelly':'Jelly 返回','recents':'概览','switch':'设置横滑至 Jelly','open':'抽屉呼出','up':'抽屉向上回弹','down':'抽屉下滑关闭'}
text('''# P0B01 · vendor_a 冷启验收

TB371FC-UNIT-A / spinel，A 槽，ACK 6.18.65。仅写 vendor_a，精确回读 109228032 字节，SHA-256 为 396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e。TWRP 写入记录见 p01-flash.log。未改 system、boot、B 槽，未提交。

## 交互测量

144 Hz 竖屏 1840×2944，原生动画和亮度设置。启动后没有注入性能属性、亲和性或手工 uclamp。先预热再测三次。抽屉 18 个图标均在首屏，向上快滑只能测回弹。概览沿用 APP_SWITCH，跨应用另测真实横滑路径。注入动作仅反映软件段。

沿用原口径，输入开始至结束后 750 ms 内启动的 Launcher VRI SurfaceFrame（含 TX），严重度 Partial + Full，Unknown 留在分母。帧时长为 FrameTimeline duration。呈现率为关联到实际 SF 呈现的唯一显示帧数减一除以首尾跨度，取三轮中位数。翻页双向动作含间歇。MOVE 仅按事件 ID、同帧 doFrame、RT token、显示 token 可匹配的路径统计。没有匹配不作零延迟处理，跨应用和按键不能等同于 Launcher 内 MOVE。
''')
hdr('动作','组','卡顿/帧','%','P50/95/99 ms','呈现帧/s','MOVE 样本','MOVE→呈现 P50/95 ms')
detail=[];power=[]
for n in ['p01p','p01h','p01j','p01r','p01s','p01d']:
 marks=jl(n+'.jsonl')
 assert len(marks)==(9 if n=='p01d' else 3)
 states=[js(n+'.'+k) for k in ['state','idle']]
 for v in states:
  assert 'vsyncRate=144.00 Hz' in str(v[2]) and str(v[2]).count('8500000 ns')==3
  assert '360287970189639681' in str(v[2])
 lat=read(n+'-latency.csv')
 for m in read(n+'-summary.csv'):
  k=m['action'];x=[float(r['toPresent']) for r in lat if r['scene']==k]
  row(names[k],n,m['jank']+'/'+m['n'],m['percent'],m['p_ms'],m['presented_fps'],len(x),('/'.join(str(pct(x,p)) for p in [50,95]) if x else '未匹配'))
 for m in read(n+'-metrics.csv'):
  detail.append([names[m['scene']],m['i'],m['j']+'/'+m['n'],m['pct'],'/'.join(m[k] for k in ('p50','p95','p99')),m['run'],m['appmiss'],m['unknown']])
 ev=read(n+'-events.csv')
 frames=read(n+'-p0frames.csv')
 blank=[int(x['ts']) for x in ev if x['name']=='drm_vblank_event']
 vbl=round(st.median([(y-x)/1e6 for x,y in zip(blank,blank[1:])]),4)
 def mean(cpu,l,end):
  h=[(int(r['ts'])/1e9,int(r['val'])/1000) for r in ev if r['name']=='cpu_frequency' and r['cpu']==cpu]
  assert h[0][0]<l and float(frames[-1]['trace_end'])>end
  return round(sum(max(0,min(end,u)-max(l,t))*freq for (t,freq),(u,_) in zip(h,h[1:]+[(float(frames[-1]['trace_end']),None)]))/(end-l))
 v=states[1][0].split()
 vv=[s.split() for i,ss,z in jl(n+'.votes') for s in ss]
 assert v[2:7]==['0.00','0.00','300000','710400','844800'] and v[10:12]==['305000000']*2,v
 g,i,a,b,h=marks[-1]
 power.append([n,vbl,max(float(x[2]) for x in vv),round(float(v[0])-b,2),'/'.join(str(mean(c,a,b+.45)) for c in '047'),'/'.join(str(mean(c,b+4,b+5)) for c in '047'),max(int(x[11])//1000000 for x in vv),st.median([int(x[12])//1000 for x in vv]),int(v[12])//1000,int(v[-1])/10])
text('## 分次明细')
hdr('场景','次','卡顿/帧','%','P50/95/99 ms','最长连续','App miss','未知')
for x in detail:row(*x)
text('''## 供电与调度

各组静置快照 top-app、foreground 均为 0，CPU 下限 300/710.4/844.8 MHz，GPU 下限与实频均 305 MHz。CPU 频率按最后一轮交互期及离手后第 4–5 秒轨迹积分，单位 MHz，顺序 0/4/7。MM8013 是交互期电池净电流中位数与静置单点，正数放电，受亮屏、USB 和后台活动影响。''')
hdr('组','vblank ms','投票峰值 %','离手 s','交互 CPU','静置 CPU','GPU 峰值','交互 mA','静置 mA','℃')
for x in power:row(*x)
text('证据包括各组 .pftrace、.jsonl、.votes、.state、.idle、-metrics.csv、-latency.csv、-cores.csv。跟踪器仍报告 systrace_parse_failure，未用无法解析的 DPU 标记作为验收依据。')
Path('P0B01-REPORT.md').write_text('\n'.join(s)+'\n',encoding='utf8')
print('\n'.join(l for l in s if l.startswith('| ') and 'p01' in l))
