from pathlib import Path
from time import strftime
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
doc=p.read_text(encoding='utf8')
def replace(a,b):
    global doc
    if doc.count(a)!=1: raise ValueError(a)
    doc=doc.replace(a,b)
replace('常规 ≥25%', '常规 ≥10%')
replace('保持 M1–M6 全部目标。中文简报，优先实机，有授权就直接推进。外部资料仅作技术证据。任务暂停时不操作设备，收到恢复指令后从下面的断点继续。','优先级按原生架构、可复现、稳定可靠、快速验证排序。只接受有真实硬件证据的最小改动，诊断探针与正式构建分离。中文简报，优先实机，按授权持续推进。机主休息时不提问，独立选择最符合本目标的实现。缺少外设或触发门禁时只隔离受阻项，继续其他可验证工作。外部资料仅作证据。')
i=doc.index('## 1. 唯一续跑记录')
j=doc.index('- 本机工作树',i)
doc=doc[:i]+'''## 1. 唯一续跑记录 · 北京时间 '''+strftime('%Y-%m-%d %H:%M')+'''

**M1 收尾。** Android 从机内 UFS 启动，`boot_id=df3ee2c4-7415-42c1-b6b8-01ba4d0af513`，ADB 在线，用户 0 已解锁，A 槽成功，早挂载 4 ms。按主机时间、boot_id、uptime 配对。USB01、Thermal01 只回归。

**断点**　机主已裁定保留 AOSP `/system/bin/cpustatsd`。只拒绝旧厂商入口，要求原生进程稳定、CPU 0–7 的 BPF 环形缓冲区生产与消费位置都前进。当前系统有原生 `/system/etc/init/cpustats.rc`，缺少内核 BTF，加载器报 ESRCH，进程因缺少 ringbuf 重启。先验证独立 BTF 候选与旧模块的真实 ABI，再单独验 Perfetto。证据在 `POWER/music02/thermal01-services/` 和 `POWER/m1-btf-01/`。

- 已证实临时加载 ACK VSOCK 核心后 `traced` 从 errno 97 恢复、Perfetto 查到 ftrace 和 sys_stats。当前内核没有固化，重启会失效。仅诊断期间从 23 个 restarting 降到 22 个。
- M2 以 `POWER/m2-baseline-01/ledger-actual.tsv` 为差集起点。旧 25 项中 21 项哈希相同，2 项内容变化，两个 qs 内核模块已由真实音频链取代，禁止复活。物理 vendor 残留 44 个 4.19 模块，逐项查加载入口后清除。保全 32/64 位 Mesa、FUSE、zRAM 与早挂载。

'''+doc[j:]
replace('25%、3784 mV','27%、3810 mV')
replace('`75f6aaafd` 截图与 WebView','`3812f2b01`、`75f6aaafd` 截图与 WebView')
replace('闭源限已核准','不允许读错填零或隐去错误，禁止引回 `perf-hal-2-2`。新增闭源依赖先隔离，不自行扩大授权。闭源限已核准')
replace('POGO 键盘 PM8150L、I²C HID','POGO 键盘 I²C HID')
replace('二选一建议。','二选一建议。若已获授权且有符合原生目标的独立路径，自行推进，禁止重复同一失败。')
for term in ('≥10%', '≥3650 mV','≥5%','≥3550 mV','97 个节点中 92 个','旧厂商入口','禁止补旧 HIDL','M6','不做开局全量审计'):
    assert term in doc
assert doc.count('## 1. 唯一')==1
temp=p.with_suffix('.tmp')
with temp.open('x',encoding='utf8',newline='\n') as f: f.write(doc)
temp.replace(p)
print(p,len(doc))
